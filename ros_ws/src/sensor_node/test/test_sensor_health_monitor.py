import json
import time
from collections import deque

import pytest
import rclpy
from rclpy.parameter import Parameter
from sensor_msgs.msg import Image

from sensor_node.health.sensor_health_monitor import SensorHealthMonitor


class FakePublisher:
    def __init__(self):
        self.messages = []

    def publish(self, message):
        self.messages.append(message)


@pytest.fixture(scope="module", autouse=True)
def ros_context():
    already_ok = rclpy.ok()
    if not already_ok:
        rclpy.init()

    yield

    if not already_ok and rclpy.ok():
        rclpy.shutdown()


@pytest.fixture
def monitor():
    node = SensorHealthMonitor()
    node.publisher = FakePublisher()

    yield node

    node.destroy_node()


def set_healthy_stream(stream, now):
    """Prepare deterministic arrival history for a healthy 15/50 Hz stream."""
    period = 1.0 / stream.expected_rate_hz
    stream.arrivals = deque([
        now - 2 * period,
        now - period,
        now,
    ])
    stream.recent_arrival_gaps = deque()
    stream.recent_timestamp_regressions = deque()
    stream.last_arrival = now
    stream.max_arrival_gap_s = 0.0
    stream.estimated_missing_messages = 0
    stream.source_timestamp_regressions = 0
    stream.source_timestamp_valid = True
    stream.total_messages = 3


def read_health(node):
    node.publish_health()
    assert node.publisher.messages
    return json.loads(node.publisher.messages[-1].data)


def test_initial_streams_report_no_data(monitor):
    result = read_health(monitor)

    assert result["overall_status"] == "STALE"
    for name in ("rgb", "depth", "imu"):
        assert result["streams"][name]["status"] == "NO_DATA"


def test_regular_streams_report_healthy(monitor):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    result = read_health(monitor)

    assert result["overall_status"] == "HEALTHY"
    for stream in result["streams"].values():
        assert stream["status"] == "HEALTHY"


def set_rate_history(stream, now, intervals, span_s):
    """Create a deterministic, gap-free arrival history."""
    stream.arrivals = deque(
        now - span_s + i * span_s / intervals
        for i in range(intervals + 1)
    )
    stream.recent_arrival_gaps = deque()
    stream.recent_timestamp_regressions = deque()
    stream.last_arrival = now
    stream.source_timestamp_valid = True
    stream.total_messages = intervals + 1


def test_camera_streams_healthy_at_minimum_rate(monitor):
    now = time.monotonic()

    # RGB above 13 Hz; Depth above 12.5 Hz.
    set_rate_history(monitor.streams["rgb"], now, 66, 4.999)
    set_rate_history(monitor.streams["depth"], now, 63, 4.999)
    set_healthy_stream(monitor.streams["imu"], now)

    result = read_health(monitor)

    assert result["streams"]["rgb"]["observed_rate_hz"] >= 13.0
    assert result["streams"]["depth"]["observed_rate_hz"] >= 12.5
    assert result["streams"]["rgb"]["status"] == "HEALTHY"
    assert result["streams"]["depth"]["status"] == "HEALTHY"


def test_camera_streams_below_minimum_rate_are_degraded(monitor):
    now = time.monotonic()

    # RGB below 13 Hz; Depth below 12.5 Hz.
    set_rate_history(monitor.streams["rgb"], now, 64, 4.999)
    set_rate_history(monitor.streams["depth"], now, 62, 4.999)
    set_healthy_stream(monitor.streams["imu"], now)

    result = read_health(monitor)

    assert result["streams"]["rgb"]["observed_rate_hz"] < 13.0
    assert result["streams"]["depth"]["observed_rate_hz"] < 12.5
    assert result["streams"]["rgb"]["status"] == "DEGRADED"
    assert result["streams"]["depth"]["status"] == "DEGRADED"


def test_imu_below_minimum_rate_is_degraded(monitor):
    now = time.monotonic()

    for name in ("rgb", "depth"):
        set_healthy_stream(monitor.streams[name], now)

    set_rate_history(monitor.streams["imu"], now, 224, 4.999)
    result = read_health(monitor)

    assert result["streams"]["imu"]["observed_rate_hz"] < 45.0
    assert result["streams"]["imu"]["status"] == "DEGRADED"


@pytest.mark.parametrize(
    ("name", "gap_s"),
    [("rgb", 0.211), ("depth", 0.351), ("imu", 0.041)],
)
def test_stream_gap_above_configured_limit_is_degraded(
    monitor, name, gap_s
):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    monitor.streams[name].recent_arrival_gaps.append((now, gap_s))
    result = read_health(monitor)

    assert result["streams"][name]["status"] == "DEGRADED"


def test_stale_stream_is_reported(monitor):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    monitor.streams["rgb"].last_arrival = now - 2.0

    result = read_health(monitor)

    assert result["streams"]["rgb"]["status"] == "STALE"
    assert result["overall_status"] == "STALE"


def test_large_arrival_gap_is_degraded(monitor):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    stream = monitor.streams["rgb"]
    gap = stream.max_arrival_gap_threshold_s + 0.001
    stream.max_arrival_gap_s = gap
    stream.recent_arrival_gaps.append((now, gap))

    result = read_health(monitor)

    assert result["streams"]["rgb"]["status"] == "DEGRADED"
    assert result["overall_status"] == "DEGRADED"


def test_timestamp_regression_is_degraded(monitor):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    stream = monitor.streams["imu"]
    stream.source_timestamp_regressions = 1
    stream.recent_timestamp_regressions.append(now)

    result = read_health(monitor)

    assert result["streams"]["imu"]["status"] == "DEGRADED"
    assert result["overall_status"] == "DEGRADED"


def test_record_detects_source_timestamp_regression(monitor):
    first = Image()
    first.header.stamp.sec = 2
    first.header.stamp.nanosec = 0

    second = Image()
    second.header.stamp.sec = 1
    second.header.stamp.nanosec = 0

    monitor.record("rgb", first)
    monitor.record("rgb", second)

    stream = monitor.streams["rgb"]
    assert stream.source_timestamp_regressions == 1
    assert len(stream.recent_timestamp_regressions) == 1
    assert stream.last_source_stamp_ns == 1_000_000_000


def test_stream_recovers_after_stale_period(monitor):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    rgb = monitor.streams["rgb"]
    rgb.last_arrival = now - 2.0

    stale_result = read_health(monitor)
    assert stale_result["streams"]["rgb"]["status"] == "STALE"

    # Simulate a resumed stream with a fresh, regular arrival history.
    recovered_now = time.monotonic()
    set_healthy_stream(rgb, recovered_now)

    recovered_result = read_health(monitor)
    assert recovered_result["streams"]["rgb"]["status"] == "HEALTHY"
    assert recovered_result["overall_status"] == "HEALTHY"


def test_stream_recovers_after_historical_arrival_gap(monitor):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    rgb = monitor.streams["rgb"]
    gap = rgb.max_arrival_gap_threshold_s + 0.001
    rgb.max_arrival_gap_s = gap
    rgb.recent_arrival_gaps.append((
        now - monitor.window_s - 0.1, gap
    ))

    # A new regular arrival expires the old gap from the window.
    monitor.record("rgb", Image())
    result = read_health(monitor)
    report = result["streams"]["rgb"]

    assert report["status"] == "HEALTHY"
    assert report["max_arrival_gap_s"] == round(gap, 4)
    assert report["recent_max_arrival_gap_s"] <= (
        rgb.max_arrival_gap_threshold_s
    )
    assert result["overall_status"] == "HEALTHY"


def test_stream_recovers_after_historical_timestamp_regression(monitor):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    imu = monitor.streams["imu"]
    imu.source_timestamp_regressions = 1
    imu.recent_timestamp_regressions.append(
        now - monitor.window_s - 0.1
    )

    # A new message expires the old regression from the window.
    monitor.record("imu", Image())
    result = read_health(monitor)
    report = result["streams"]["imu"]

    assert report["status"] == "HEALTHY"
    assert report["recent_timestamp_regressions"] == 0
    assert report["source_timestamp_regressions"] == 1
    assert result["overall_status"] == "HEALTHY"


@pytest.mark.parametrize("failed_stream", ["rgb", "depth", "imu"])
def test_stale_fault_is_isolated_to_affected_stream(
    monitor, failed_stream
):
    now = time.monotonic()

    for stream in monitor.streams.values():
        set_healthy_stream(stream, now)

    monitor.streams[failed_stream].last_arrival = now - 2.0

    result = read_health(monitor)

    assert result["streams"][failed_stream]["status"] == "STALE"

    for name in ("rgb", "depth", "imu"):
        if name != failed_stream:
            assert result["streams"][name]["status"] == "HEALTHY"

    assert result["overall_status"] == "STALE"


def test_health_json_contains_required_fields(monitor):
    result = read_health(monitor)

    assert "timestamp_monotonic_s" in result
    assert "overall_status" in result
    assert set(result["streams"]) == {"rgb", "depth", "imu"}

    required = {
        "topic",
        "status",
        "observed_rate_hz",
        "expected_rate_hz",
        "last_message_age_s",
        "total_messages",
        "max_arrival_gap_s",
        "recent_max_arrival_gap_s",
        "recent_timestamp_regressions",
        "estimated_missing_messages",
        "source_timestamp_valid",
        "source_timestamp_regressions",
    }

    for stream in result["streams"].values():
        assert required.issubset(stream.keys())


def test_default_sensor_topics(monitor):
    assert monitor.streams["rgb"].topic == (
        "/camera/camera/color/image_raw"
    )
    assert monitor.streams["depth"].topic == (
        "/camera/camera/depth/image_rect_raw"
    )
    assert monitor.streams["imu"].topic == (
        "/uas1/mavros/imu/data_raw"
    )


def test_custom_sensor_topics_are_applied():
    overrides = [
        Parameter("rgb_topic", value="/test/rgb"),
        Parameter("depth_topic", value="/test/depth"),
        Parameter("imu_topic", value="/test/imu"),
    ]

    node = SensorHealthMonitor(parameter_overrides=overrides)

    try:
        assert node.streams["rgb"].topic == "/test/rgb"
        assert node.streams["depth"].topic == "/test/depth"
        assert node.streams["imu"].topic == "/test/imu"
    finally:
        node.destroy_node()
