
#!/usr/bin/env python3
"""
SM-C.3.8.5 — Offline accelerometer dataset analysis

Reads:
    SM-C3_NEW_ACCEL_DATA/P0/P0_R1 ...
    SM-C3_NEW_ACCEL_DATA/P5/P5_R3

Topic:
    /uas1/mavros/imu/data_raw

Outputs:
    data/strix/SMC3_Accel_Analysis/
        recording_statistics.csv
        position_summary.csv
        sample_quality.csv
        window_statistics.csv
        analysis_summary.txt

This script performs statistical analysis only.
It does not modify ROS bags or FCU parameters.
"""

import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path

import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parent

DATASET_DIR = ROOT / "SM-C3_NEW_ACCEL_DATA"

OUTPUT_DIR = (
    ROOT / "data" / "strix" / "SMC3_Accel_Analysis"
)

TOPIC = "/uas1/mavros/imu/data_raw"
MESSAGE_TYPE = "sensor_msgs/msg/Imu"

POSES = ["P0", "P1", "P2", "P3", "P4", "P5"]
REPEATS = ["R1", "R2", "R3"]

AXES = ["x", "y", "z"]

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

ImuMessage = get_message(MESSAGE_TYPE)


# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------

def safe_mean(values):
    return statistics.mean(values) if values else float("nan")


def safe_std(values):
    return (
        statistics.stdev(values)
        if len(values) >= 2
        else float("nan")
    )


def safe_median(values):
    return statistics.median(values) if values else float("nan")


def safe_min(values):
    return min(values) if values else float("nan")


def safe_max(values):
    return max(values) if values else float("nan")


def acceleration_magnitude(ax, ay, az):
    return math.sqrt(ax * ax + ay * ay + az * az)


def header_timestamp_ns(msg):
    stamp = msg.header.stamp
    return int(stamp.sec) * 1_000_000_000 + int(stamp.nanosec)


def timestamp_metrics(timestamps):
    """
    Analyze positive timestamp intervals.

    No resampling or interpolation is performed.
    """

    if len(timestamps) < 2:
        return {
            "interval_count": 0,
            "median_interval_ms": float("nan"),
            "mean_interval_ms": float("nan"),
            "min_interval_ms": float("nan"),
            "max_interval_ms": float("nan"),
            "nonpositive_intervals": 0,
            "intervals_over_1_5x_median": 0,
            "estimated_rate_hz": float("nan"),
        }

    intervals = [
        (timestamps[i] - timestamps[i - 1]) / 1e6
        for i in range(1, len(timestamps))
    ]

    nonpositive = sum(dt <= 0 for dt in intervals)
    positive = [dt for dt in intervals if dt > 0]

    if not positive:
        return {
            "interval_count": len(intervals),
            "median_interval_ms": float("nan"),
            "mean_interval_ms": float("nan"),
            "min_interval_ms": float("nan"),
            "max_interval_ms": float("nan"),
            "nonpositive_intervals": nonpositive,
            "intervals_over_1_5x_median": 0,
            "estimated_rate_hz": float("nan"),
        }

    median_dt = statistics.median(positive)

    large_intervals = sum(
        dt > 1.5 * median_dt for dt in positive
    )

    return {
        "interval_count": len(intervals),
        "median_interval_ms": median_dt,
        "mean_interval_ms": statistics.mean(positive),
        "min_interval_ms": min(positive),
        "max_interval_ms": max(positive),
        "nonpositive_intervals": nonpositive,
        "intervals_over_1_5x_median": large_intervals,
        "estimated_rate_hz": 1000.0 / median_dt,
    }


def read_bag(bag_path):
    """
    Read one ROS 2 SQLite bag.

    Returns:
        acceleration samples,
        bag timestamps,
        message header timestamps,
        quality counters
    """

    storage_options = rosbag2_py.StorageOptions(
        uri=str(bag_path),
        storage_id="sqlite3",
    )

    converter_options = rosbag2_py.ConverterOptions(
        input_serialization_format="cdr",
        output_serialization_format="cdr",
    )

    reader = rosbag2_py.SequentialReader()
    reader.open(storage_options, converter_options)

    topics = {
        item.name: item.type
        for item in reader.get_all_topics_and_types()
    }

    if TOPIC not in topics:
        raise RuntimeError(
            f"Expected topic missing: {TOPIC}"
        )

    if topics[TOPIC] != MESSAGE_TYPE:
        raise RuntimeError(
            f"Unexpected type on {TOPIC}: {topics[TOPIC]}"
        )

    samples = []

    bag_timestamps = []
    header_timestamps = []

    invalid_acceleration = 0
    zero_header_timestamps = 0

    while reader.has_next():

        topic, serialized_data, bag_timestamp = (
            reader.read_next()
        )

        if topic != TOPIC:
            continue

        msg = deserialize_message(
            serialized_data,
            ImuMessage,
        )

        bag_timestamp = int(bag_timestamp)
        header_timestamp = header_timestamp_ns(msg)

        bag_timestamps.append(bag_timestamp)
        header_timestamps.append(header_timestamp)

        if header_timestamp == 0:
            zero_header_timestamps += 1

        # Accelerometer [m/s²]
        ax = float(msg.linear_acceleration.x)
        ay = float(msg.linear_acceleration.y)
        az = float(msg.linear_acceleration.z)

        if not all(math.isfinite(v) for v in (ax, ay, az)):
            invalid_acceleration += 1
            continue

        # Gyroscope [rad/s]
        gx = float(msg.angular_velocity.x)
        gy = float(msg.angular_velocity.y)
        gz = float(msg.angular_velocity.z)

        gyro_valid = all(
            math.isfinite(v) for v in (gx, gy, gz)
        )

        if not gyro_valid:
            gx = gy = gz = float("nan")

        samples.append({
            "header_time_s": header_timestamp / 1e9,

            "ax": ax,
            "ay": ay,
            "az": az,
            "magnitude": acceleration_magnitude(
                ax, ay, az
            ),

            "gx": gx,
            "gy": gy,
            "gz": gz,
            "gyro_magnitude": (
                math.sqrt(gx * gx + gy * gy + gz * gz)
                if gyro_valid else float("nan")
            ),
        })

    quality = {
        "total_messages": len(bag_timestamps),
        "valid_acceleration_samples": len(samples),
        "invalid_acceleration_samples": invalid_acceleration,
        "zero_header_timestamps": zero_header_timestamps,
    }

    return (
        samples,
        bag_timestamps,
        header_timestamps,
        quality,
    )


# ---------------------------------------------------------
# RECORDING ANALYSIS
# ---------------------------------------------------------

def analyze_recording(pose, repeat, bag_path):

    print(f"Processing {pose}/{repeat} ...")

    (
        samples,
        bag_timestamps,
        header_timestamps,
        quality,
    ) = read_bag(bag_path)

    if not samples:
        raise RuntimeError(
            f"No valid acceleration samples in {bag_path}"
        )

    axis_values = {
        axis: [sample[f"a{axis}"] for sample in samples]
        for axis in AXES
    }

    magnitude_values = [
        sample["magnitude"] for sample in samples
    ]

    bag_time = timestamp_metrics(bag_timestamps)
    header_time = timestamp_metrics(header_timestamps)

    recording_duration_s = (
        (max(bag_timestamps) - min(bag_timestamps)) / 1e9
        if len(bag_timestamps) >= 2
        else float("nan")
    )

    result = {
        "pose": pose,
        "repeat": repeat,
        "bag_path": str(bag_path.relative_to(ROOT)),
        "sample_count": len(samples),
        "total_messages": quality["total_messages"],
        "duration_s": recording_duration_s,
    }

    for axis in AXES:
        values = axis_values[axis]

        result[f"{axis}_mean"] = safe_mean(values)
        result[f"{axis}_std"] = safe_std(values)
        result[f"{axis}_median"] = safe_median(values)
        result[f"{axis}_min"] = safe_min(values)
        result[f"{axis}_max"] = safe_max(values)

    result["magnitude_mean"] = safe_mean(magnitude_values)
    result["magnitude_std"] = safe_std(magnitude_values)

    quality_result = {
        "pose": pose,
        "repeat": repeat,
        "sample_count": len(samples),
        **quality,
        "bag_duration_s": recording_duration_s,
    }

    for prefix, metrics in [
        ("bag", bag_time),
        ("header", header_time),
    ]:
        for key, value in metrics.items():
            quality_result[f"{prefix}_{key}"] = value

    window_results = analyze_windows(
        pose,
        repeat,
        samples,
        window_s=5.0,
    )

    return result, quality_result, window_results




# ---------------------------------------------------------
# TIME-WINDOW ACCELEROMETER / GYROSCOPE ANALYSIS
# ---------------------------------------------------------

def analyze_windows(pose, repeat, samples, window_s=5.0):
    """
    Calculate descriptive statistics in fixed-duration windows.

    Uses IMU header timestamps.
    No interpolation, resampling, or automatic rejection.
    """

    if not samples:
        return []

    t0 = samples[0]["header_time_s"]
    grouped = defaultdict(list)

    for sample in samples:
        elapsed = sample["header_time_s"] - t0

        if elapsed < 0:
            continue

        window_index = int(elapsed // window_s)
        grouped[window_index].append(sample)

    results = []

    for index in sorted(grouped):
        block = grouped[index]

        row = {
            "pose": pose,
            "repeat": repeat,
            "window_index": index,
            "window_start_s": index * window_s,
            "window_end_s": (index + 1) * window_s,
            "sample_count": len(block),
        }

        # Accelerometer statistics
        for axis in AXES:
            values = [s[f"a{axis}"] for s in block]
            row[f"acc_{axis}_mean"] = safe_mean(values)
            row[f"acc_{axis}_std"] = safe_std(values)

        acc_magnitude = [s["magnitude"] for s in block]
        row["acc_magnitude_mean"] = safe_mean(acc_magnitude)
        row["acc_magnitude_std"] = safe_std(acc_magnitude)

        # Gyroscope statistics; invalid gyro samples are excluded.
        valid_gyro = [
            s for s in block
            if all(
                math.isfinite(s[f"g{axis}"])
                for axis in AXES
            )
        ]

        row["gyro_valid_samples"] = len(valid_gyro)

        for axis in AXES:
            values = [s[f"g{axis}"] for s in valid_gyro]

            row[f"gyro_{axis}_mean"] = safe_mean(values)
            row[f"gyro_{axis}_std"] = safe_std(values)
            row[f"gyro_{axis}_max_abs"] = (
                max(abs(v) for v in values)
                if values else float("nan")
            )

        gyro_magnitudes = [
            s["gyro_magnitude"] for s in valid_gyro
        ]

        row["gyro_magnitude_mean"] = safe_mean(
            gyro_magnitudes
        )
        row["gyro_magnitude_max"] = safe_max(
            gyro_magnitudes
        )

        results.append(row)

    return results

# ---------------------------------------------------------
# POSITION-LEVEL REPEATABILITY
# ---------------------------------------------------------

def analyze_positions(recording_results):

    grouped = defaultdict(list)

    for result in recording_results:
        grouped[result["pose"]].append(result)

    position_results = []

    for pose in POSES:

        records = grouped[pose]

        if not records:
            continue

        row = {
            "pose": pose,
            "repeat_count": len(records),
            "total_samples": sum(
                r["sample_count"] for r in records
            ),
        }

        for axis in AXES:

            repeat_means = [
                r[f"{axis}_mean"] for r in records
            ]

            row[f"{axis}_mean_across_repeats"] = (
                safe_mean(repeat_means)
            )

            row[f"{axis}_between_repeat_std"] = (
                safe_std(repeat_means)
            )

            row[f"{axis}_repeat_min"] = safe_min(repeat_means)
            row[f"{axis}_repeat_max"] = safe_max(repeat_means)

        magnitude_means = [
            r["magnitude_mean"] for r in records
        ]

        row["magnitude_mean_across_repeats"] = (
            safe_mean(magnitude_means)
        )

        row["magnitude_between_repeat_std"] = (
            safe_std(magnitude_means)
        )

        position_results.append(row)

    return position_results


# ---------------------------------------------------------
# CSV OUTPUT
# ---------------------------------------------------------

def write_csv(filename, rows):

    if not rows:
        print(f"WARNING: No rows for {filename}")
        return

    filepath = OUTPUT_DIR / filename

    fieldnames = list(rows[0].keys())

    with open(filepath, "w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved: {filepath}")


# ---------------------------------------------------------
# SUMMARY
# ---------------------------------------------------------

def write_summary(
    recording_results,
    position_results,
    quality_results,
):

    path = OUTPUT_DIR / "analysis_summary.txt"

    total_samples = sum(
        r["sample_count"] for r in recording_results
    )

    total_messages = sum(
        r["total_messages"] for r in recording_results
    )

    invalid_samples = sum(
        r["invalid_acceleration_samples"]
        for r in quality_results
    )

    lines = [
        "SM-C.3.8.5 — ACCELEROMETER DATASET ANALYSIS",
        "=" * 65,
        "",
        f"Dataset directory: {DATASET_DIR}",
        f"Topic: {TOPIC}",
        f"Message type: {MESSAGE_TYPE}",
        "",
        "DATASET INVENTORY",
        "-" * 65,
        f"Recordings processed: {len(recording_results)}",
        f"Expected recordings: 18",
        f"Total messages: {total_messages}",
        f"Valid acceleration samples: {total_samples}",
        f"Invalid acceleration samples: {invalid_samples}",
        "",
        "POSITION SUMMARY",
        "-" * 65,
    ]

    for row in position_results:

        lines.append(
            f"{row['pose']}: "
            f"repeats={row['repeat_count']}, "
            f"samples={row['total_samples']}"
        )

        lines.append(
            "  Mean acceleration [m/s²]: "
            f"X={row['x_mean_across_repeats']:.6f}, "
            f"Y={row['y_mean_across_repeats']:.6f}, "
            f"Z={row['z_mean_across_repeats']:.6f}"
        )

        lines.append(
            "  Between-repeat standard deviation [m/s²]: "
            f"X={row['x_between_repeat_std']:.6f}, "
            f"Y={row['y_between_repeat_std']:.6f}, "
            f"Z={row['z_between_repeat_std']:.6f}"
        )

        lines.append(
            "  Mean magnitude [m/s²]: "
            f"{row['magnitude_mean_across_repeats']:.6f}"
        )

    lines.extend([
        "",
        "QUALITY NOTES",
        "-" * 65,
        "- Original pose labels have been preserved.",
        "- No samples have been interpolated or resampled.",
        "- Invalid acceleration samples are excluded from statistics.",
        "- Bag timestamps and message header timestamps are assessed separately.",
        "- Timestamp gaps are flagged relative to each recording's median interval.",
        "- Between-repeat standard deviation describes repeatability of recording means.",
        "",
        "CALIBRATION STATUS",
        "-" * 65,
        "This analysis does not estimate or accept calibration parameters.",
        "Bias, scale-factor and cross-axis model fitting are separate steps.",
        "Physical orientation labels must be independently supported.",
        "No FCU parameters have been modified.",
        "",
    ])

    path.write_text("\n".join(lines))

    print(f"Saved: {path}")


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():

    print("=" * 65)
    print("SM-C.3.8.5 — ACCELEROMETER DATASET ANALYSIS")
    print("=" * 65)

    recording_results = []
    quality_results = []
    window_results_all = []

    missing = []

    for pose in POSES:

        for repeat in REPEATS:

            bag_path = (
                DATASET_DIR
                / pose
                / f"{pose}_{repeat}"
            )

            if not bag_path.is_dir():
                missing.append(str(bag_path))
                continue

            try:

                result, quality, window_results = analyze_recording(
                    pose,
                    repeat,
                    bag_path,
                )

                recording_results.append(result)
                quality_results.append(quality)
                window_results_all.extend(window_results)

            except Exception as error:

                print(
                    f"ERROR processing {pose}/{repeat}: "
                    f"{error}"
                )

    if missing:

        print("\nMISSING RECORDINGS:")

        for item in missing:
            print("  ", item)

    expected = len(POSES) * len(REPEATS)

    if len(recording_results) != expected:

        raise RuntimeError(
            f"Only {len(recording_results)}/{expected} "
            "recordings were processed successfully. "
            "Inspect errors before using the results."
        )

    position_results = analyze_positions(
        recording_results
    )

    write_csv(
        "recording_statistics.csv",
        recording_results,
    )

    write_csv(
        "position_summary.csv",
        position_results,
    )

    write_csv(
        "sample_quality.csv",
        quality_results,
    )

    write_csv(
        "window_statistics.csv",
        window_results_all,
    )

    write_summary(
        recording_results,
        position_results,
        quality_results,
    )

    print("\n" + "=" * 65)
    print("ANALYSIS COMPLETED")
    print("=" * 65)

    print("Recordings:", len(recording_results))
    print(
        "Valid samples:",
        sum(r["sample_count"] for r in recording_results),
    )

    print("Five-second windows:", len(window_results_all))
    print("Output directory:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
