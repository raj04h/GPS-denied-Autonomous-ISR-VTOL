
"""Monitor RGB, depth, and IMU arrival health and timestamp integrity."""
import os

import json
import queue
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from collections import deque
from dataclasses import dataclass, field

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, Imu
from std_msgs.msg import String


@dataclass
class StreamState:
    """Track arrival timing and source timestamps for one stream."""

    topic: str
    expected_rate_hz: float
    minimum_rate_hz: float
    max_arrival_gap_threshold_s: float
    stale_after_s: float
    arrivals: deque = field(default_factory=deque)
    recent_arrival_gaps: deque = field(default_factory=deque)
    recent_timestamp_regressions: deque = field(default_factory=deque)
    total_messages: int = 0
    last_arrival: float = 0.0
    max_arrival_gap_s: float = 0.0
    estimated_missing_messages: int = 0
    last_source_stamp_ns: int = 0
    source_timestamp_regressions: int = 0
    source_timestamp_valid: bool = False


class SensorHealthMonitor(Node):
    """Publish health summaries for RGB, depth, and IMU streams."""

    def __init__(self, parameter_overrides=None):
        super().__init__(
            "sensor_health_monitor",
            parameter_overrides=parameter_overrides,
        )

        self.declare_parameter("window_s", 5.0)
        self.declare_parameter("publish_rate_hz", 1.0)
        self.declare_parameter("expected_camera_rate_hz", 15.0)
        self.declare_parameter("expected_imu_rate_hz", 50.0)
        self.declare_parameter("stale_after_s", 1.0)
        self.declare_parameter("gap_warning_factor", 1.8)

        self.declare_parameter(
            "event_log_path",
            str((
                Path(os.environ.get(
                    "UAV_PROJECT_ROOT",
                    str(Path.home() / "UAV_V2"),
                )).expanduser().resolve()
                / "logs"
                / "sensor_management"
                / "sensor_health_events.jsonl"
            )),
        )

        self.declare_parameter("rgb_min_rate_hz", 13.0)
        self.declare_parameter("depth_min_rate_hz", 12.5)
        self.declare_parameter("imu_min_rate_hz", 45.0)

        self.declare_parameter("rgb_max_gap_s", 0.210)
        self.declare_parameter("depth_max_gap_s", 0.350)
        self.declare_parameter("imu_max_gap_s", 0.040)

        # Sensor topics are configurable; acquisition remains external.
        self.declare_parameter(
            "rgb_topic", "/camera/camera/color/image_raw"
        )
        self.declare_parameter(
            "depth_topic", "/camera/camera/depth/image_rect_raw"
        )
        self.declare_parameter(
            "imu_topic", "/uas1/mavros/imu/data_raw"
        )

        self.window_s = max(
            1.0, float(self.get_parameter("window_s").value)
        )
        camera_rate = float(
            self.get_parameter("expected_camera_rate_hz").value
        )
        imu_rate = float(
            self.get_parameter("expected_imu_rate_hz").value
        )
        stale_after = float(
            self.get_parameter("stale_after_s").value
        )
        self.gap_warning_factor = max(
            1.0, float(self.get_parameter("gap_warning_factor").value)
        )

        rgb_min_rate = float(
            self.get_parameter("rgb_min_rate_hz").value
        )
        depth_min_rate = float(
            self.get_parameter("depth_min_rate_hz").value
        )
        imu_min_rate = float(
            self.get_parameter("imu_min_rate_hz").value
        )

        rgb_max_gap = float(
            self.get_parameter("rgb_max_gap_s").value
        )
        depth_max_gap = float(
            self.get_parameter("depth_max_gap_s").value
        )
        imu_max_gap = float(
            self.get_parameter("imu_max_gap_s").value
        )

        rgb_topic = str(self.get_parameter("rgb_topic").value)
        depth_topic = str(self.get_parameter("depth_topic").value)
        imu_topic = str(self.get_parameter("imu_topic").value)

        self.streams = {
            "rgb": StreamState(
                rgb_topic, camera_rate, rgb_min_rate,
                rgb_max_gap, stale_after,
            ),
            "depth": StreamState(
                depth_topic, camera_rate, depth_min_rate,
                depth_max_gap, stale_after,
            ),
            "imu": StreamState(
                imu_topic, imu_rate, imu_min_rate,
                imu_max_gap, stale_after,
            ),
        }

        message_types = {"rgb": Image, "depth": Image, "imu": Imu}

        for name, state in self.streams.items():
            self.create_subscription(
                message_types[name],
                state.topic,
                lambda msg, stream_name=name: self.record(
                    stream_name, msg
                ),
                qos_profile_sensor_data,
            )

        # D2.10: persistent event logging.
        self._previous_statuses = {}
        self._fault_active = {}

        configured_log_path = str(
            self.get_parameter("event_log_path").value
        )
        self.event_log_path = Path(configured_log_path).expanduser()

        self._event_queue = queue.Queue(maxsize=1000)
        self._event_logger_enabled = True

        try:
            self.event_log_path.parent.mkdir(
                parents=True, exist_ok=True
            )
        except OSError as exc:
            self._event_logger_enabled = False
            self.get_logger().error(
                f"Event logging disabled; cannot create log directory "
                f"{self.event_log_path.parent}: {exc}"
            )

        self._event_writer_thread = threading.Thread(
            target=self._event_writer,
            name="sensor-health-event-writer",
            daemon=True,
        )

        if self._event_logger_enabled:
            self._event_writer_thread.start()
            self.get_logger().info(
                f"D2.10 event log: {self.event_log_path}"
            )

        self.publisher = self.create_publisher(
            String, "/sensor_management/health", 10
        )

        publish_rate = max(
            0.1, float(self.get_parameter("publish_rate_hz").value)
        )
        self.timer = self.create_timer(
            1.0 / publish_rate, self.publish_health
        )

        self.get_logger().info(
            "Sensor health monitor started. "
            f"RGB: {rgb_topic} | "
            f"Depth: {depth_topic} | "
            f"IMU: {imu_topic}"
        )

    def _event_writer(self):
        """Write queued health events to append-only JSONL storage."""
        while True:
            event = self._event_queue.get()

            try:
                if event is None:
                    return

                with self.event_log_path.open(
                    "a", encoding="utf-8"
                ) as log_file:
                    log_file.write(
                        json.dumps(event, sort_keys=True) + "\n"
                    )
                    log_file.flush()

            except OSError as exc:
                self.get_logger().warning(
                    f"D2.10 event write failed for "
                    f"{self.event_log_path}: {exc}"
                )

            finally:
                self._event_queue.task_done()

    def _log_state_transition(
        self, component, current_status, now, topic=None
    ):
        """Queue one event when a component's health state changes."""
        previous_status = self._previous_statuses.get(component)
        fault_active = self._fault_active.get(component, False)

        if previous_status == current_status:
            return

        if previous_status is None:
            event_type = "INITIAL_BASELINE"

        elif current_status == "HEALTHY" and fault_active:
            event_type = "RECOVERY_DETECTED"
            self._fault_active[component] = False

        elif (
            current_status in ("NO_DATA", "STALE", "DEGRADED")
            and not fault_active
        ):
            event_type = "FAULT_DETECTED"
            self._fault_active[component] = True

        else:
            event_type = "STATE_CHANGED"

        self._previous_statuses[component] = current_status

        event = {
            "event_type": event_type,
            "component": component,
            "previous_status": previous_status,
            "current_status": current_status,
            "timestamp_monotonic_s": round(now, 6),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }

        if topic is not None:
            event["topic"] = topic

        if not self._event_logger_enabled:
            return

        try:
            self._event_queue.put_nowait(event)
        except queue.Full:
            self.get_logger().warning(
                "D2.10 event queue full; "
                "dropping health transition event"
            )

    def _close_event_logger(self):
        """Drain queued events and stop the background writer."""
        if not self._event_logger_enabled:
            return

        if self._event_writer_thread.is_alive():
            self._event_queue.put(None)
            self._event_writer_thread.join(timeout=5.0)

            if self._event_writer_thread.is_alive():
                self.get_logger().warning(
                    "D2.10 event writer did not stop within 5 seconds"
                )

    def record(self, name, msg):
        """Record arrival time and inspect the message's source timestamp."""
        now = time.monotonic()
        stream = self.streams[name]

        if stream.last_arrival > 0.0:
            gap = now - stream.last_arrival
            stream.max_arrival_gap_s = max(
                stream.max_arrival_gap_s, gap
            )
            stream.recent_arrival_gaps.append((now, gap))

            expected_period = 1.0 / stream.expected_rate_hz

            if gap > self.gap_warning_factor * expected_period:
                estimated = max(
                    1, round(gap / expected_period) - 1
                )
                stream.estimated_missing_messages += estimated

        stamp = msg.header.stamp
        stamp_ns = (
            int(stamp.sec) * 1_000_000_000
            + int(stamp.nanosec)
        )

        if stamp_ns > 0:
            if (
                stream.last_source_stamp_ns > 0
                and stamp_ns < stream.last_source_stamp_ns
            ):
                stream.source_timestamp_regressions += 1
                stream.recent_timestamp_regressions.append(now)

            stream.last_source_stamp_ns = stamp_ns
            stream.source_timestamp_valid = True

        else:
            stream.source_timestamp_valid = False

        stream.arrivals.append(now)
        stream.last_arrival = now
        stream.total_messages += 1

        while (
            stream.arrivals
            and now - stream.arrivals[0] > self.window_s
        ):
            stream.arrivals.popleft()

        while (
            stream.recent_arrival_gaps
            and now - stream.recent_arrival_gaps[0][0] > self.window_s
        ):
            stream.recent_arrival_gaps.popleft()

        while (
            stream.recent_timestamp_regressions
            and now - stream.recent_timestamp_regressions[0]
            > self.window_s
        ):
            stream.recent_timestamp_regressions.popleft()

    def publish_health(self):
        """Publish stream diagnostics and an aggregate status."""
        now = time.monotonic()
        results = {}

        for name, stream in self.streams.items():
            age = (
                now - stream.last_arrival
                if stream.last_arrival > 0.0
                else None
            )

            times = list(stream.arrivals)

            rate = (
                (len(times) - 1) / (times[-1] - times[0])
                if len(times) >= 2 and times[-1] > times[0]
                else 0.0
            )

            recent_max_gap = max(
                (gap for _, gap in stream.recent_arrival_gaps),
                default=0.0,
            )

            recent_regressions = len(
                stream.recent_timestamp_regressions
            )

            gap_warning = (
                recent_max_gap
                > stream.max_arrival_gap_threshold_s
            )

            if age is None:
                status = "NO_DATA"

            elif age > stream.stale_after_s:
                status = "STALE"

            elif rate < stream.minimum_rate_hz:
                status = "DEGRADED"

            elif gap_warning or recent_regressions > 0:
                status = "DEGRADED"

            else:
                status = "HEALTHY"

            results[name] = {
                "topic": stream.topic,
                "status": status,
                "observed_rate_hz": round(rate, 2),
                "expected_rate_hz": stream.expected_rate_hz,
                "last_message_age_s": (
                    round(age, 3) if age is not None else None
                ),
                "total_messages": stream.total_messages,
                "max_arrival_gap_s": round(
                    stream.max_arrival_gap_s, 4
                ),
                "recent_max_arrival_gap_s": round(
                    recent_max_gap, 4
                ),
                "recent_timestamp_regressions": recent_regressions,
                "estimated_missing_messages": (
                    stream.estimated_missing_messages
                ),
                "source_timestamp_valid": (
                    stream.source_timestamp_valid
                ),
                "source_timestamp_regressions": (
                    stream.source_timestamp_regressions
                ),
            }

        statuses = [
            item["status"] for item in results.values()
        ]

        if any(
            status in ("NO_DATA", "STALE")
            for status in statuses
        ):
            overall = "STALE"

        elif any(status == "DEGRADED" for status in statuses):
            overall = "DEGRADED"

        else:
            overall = "HEALTHY"

        # Log transitions without changing the existing health JSON schema.
        for name, stream_result in results.items():
            self._log_state_transition(
                name,
                stream_result["status"],
                now,
                stream_result["topic"],
            )

        self._log_state_transition("overall", overall, now)

        message = String()
        message.data = json.dumps({
            "timestamp_monotonic_s": round(now, 6),
            "overall_status": overall,
            "streams": results,
        })

        self.publisher.publish(message)


def main(args=None):
    rclpy.init(args=args)
    node = SensorHealthMonitor()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node._close_event_logger()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
