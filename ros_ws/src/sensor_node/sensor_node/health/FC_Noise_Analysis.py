import os
import sys
import sqlite3
import struct
import argparse
import traceback

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")


# ====================================================================
# 1. PROJECT PATH CONFIGURATION
# ====================================================================

PROJECT_ROOT = (
    "/mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL"
)

DATA_DIR = os.path.join(
    PROJECT_ROOT,
    "data",
    "strix"
)

DEFAULT_BAG = os.path.join(
    DATA_DIR,
    "stationary_120s",
    "strix_stationary_clean_120s_0.db3"
)

DEFAULT_OUTPUT_DIR = os.path.join(
    DATA_DIR,
    "SMC3_Allan_Analysis"
)

TOPIC = "/uas1/mavros/imu/data_raw"

G_STANDARD = 9.80665

MIN_OVERLAPPING_TERMS = 10

TIMESTAMP_WARNING_THRESHOLD = 0.05


# ====================================================================
# 2. ROS 2 CDR MESSAGE DECODING
# ====================================================================

def decode_imu(blob):

    offset = 4

    def align(n):

        nonlocal offset

        offset = (
            4
            + ((offset - 4 + n - 1) // n) * n
        )

    def read_i32():

        nonlocal offset

        align(4)

        value = struct.unpack_from(
            "<i",
            blob,
            offset
        )[0]

        offset += 4

        return value

    def read_u32():

        nonlocal offset

        align(4)

        value = struct.unpack_from(
            "<I",
            blob,
            offset
        )[0]

        offset += 4

        return value

    def read_f64(count):

        nonlocal offset

        align(8)

        value = np.array(
            struct.unpack_from(
                "<" + "d" * count,
                blob,
                offset
            )
        )

        offset += 8 * count

        return value

    sec = read_i32()

    nsec = read_u32()

    string_length = read_u32()

    frame_id = blob[
        offset:offset + string_length - 1
    ].decode("utf-8")

    offset += string_length

    orientation = read_f64(4)

    orientation_covariance = read_f64(9)

    gyro = read_f64(3)

    gyro_covariance = read_f64(9)

    accel = read_f64(3)

    accel_covariance = read_f64(9)

    timestamp = sec + nsec * 1e-9

    return {

        "timestamp": timestamp,

        "frame_id": frame_id,

        "gyro_x": gyro[0],
        "gyro_y": gyro[1],
        "gyro_z": gyro[2],

        "accel_x": accel[0],
        "accel_y": accel[1],
        "accel_z": accel[2],

        "orientation_available": (
            orientation_covariance[0] != -1
        ),

        "gyro_cov_x": gyro_covariance[0],
        "gyro_cov_y": gyro_covariance[4],
        "gyro_cov_z": gyro_covariance[8],

        "accel_cov_x": accel_covariance[0],
        "accel_cov_y": accel_covariance[4],
        "accel_cov_z": accel_covariance[8]

    }


# ====================================================================
# 3. LOAD ROS 2 SQLITE BAG
# ====================================================================

def load_rosbag(db_path):

    print("\n[1/8] Loading ROS 2 SQLite bag...")

    if not os.path.isfile(db_path):

        raise FileNotFoundError(
            f"Bag file not found:\n{db_path}"
        )

    connection = sqlite3.connect(db_path)

    try:

        topic_rows = connection.execute(
            "SELECT id, name FROM topics"
        ).fetchall()

        topic_map = {
            name: topic_id
            for topic_id, name in topic_rows
        }

        if TOPIC not in topic_map:

            raise RuntimeError(
                f"Required topic not found: {TOPIC}\n"
                f"Available topics: {list(topic_map.keys())}"
            )

        topic_id = topic_map[TOPIC]

        messages = connection.execute(
            """
            SELECT timestamp, data
            FROM messages
            WHERE topic_id = ?
            ORDER BY timestamp
            """,
            (topic_id,)
        ).fetchall()

    finally:

        connection.close()

    if not messages:

        raise RuntimeError(
            f"No messages found on {TOPIC}"
        )

    records = []

    for index, (_, blob) in enumerate(messages):

        try:

            records.append(
                decode_imu(blob)
            )

        except Exception as error:

            raise RuntimeError(
                f"Message decoding failed at index "
                f"{index}: {error}"
            ) from error

    df = pd.DataFrame(records)

    df["elapsed_time"] = (
        df["timestamp"]
        - df["timestamp"].iloc[0]
    )

    print("Messages decoded:", len(df))

    print(
        "Frame IDs:",
        df["frame_id"].unique().tolist()
    )

    return df


# ====================================================================
# 4. TIMESTAMP ANALYSIS
# ====================================================================

def analyze_timestamps(df):

    print("\n[2/8] Timestamp integrity analysis...")

    timestamps = df["timestamp"].to_numpy()

    dt = np.diff(timestamps)

    if len(dt) == 0:

        raise RuntimeError(
            "Insufficient samples for timestamp analysis."
        )

    if not np.all(np.isfinite(dt)):

        raise RuntimeError(
            "Non-finite timestamp intervals detected."
        )

    nonpositive = int(np.sum(dt <= 0))

    if nonpositive:

        raise RuntimeError(
            f"{nonpositive} non-positive timestamp intervals."
        )

    median_dt = float(np.median(dt))

    mean_dt = float(np.mean(dt))

    std_dt = float(np.std(dt, ddof=1))

    min_dt = float(np.min(dt))

    max_dt = float(np.max(dt))

    sample_rate = 1.0 / median_dt

    relative_deviation = np.abs(
        dt - median_dt
    ) / median_dt

    max_relative_deviation = float(
        np.max(relative_deviation)
    )

    rms_jitter = float(
        np.sqrt(
            np.mean(
                (dt - median_dt) ** 2
            )
        )
    )

    uniformity_warning = (
        max_relative_deviation
        > TIMESTAMP_WARNING_THRESHOLD
    )

    result = {

        "sample_count": len(df),

        "duration": float(
            timestamps[-1] - timestamps[0]
        ),

        "mean_dt": mean_dt,

        "median_dt": median_dt,

        "std_dt": std_dt,

        "min_dt": min_dt,

        "max_dt": max_dt,

        "sample_rate": sample_rate,

        "rms_jitter": rms_jitter,

        "max_relative_deviation": max_relative_deviation,

        "intervals_below_10ms": int(
            np.sum(dt < 0.010)
        ),

        "intervals_above_30ms": int(
            np.sum(dt > 0.030)
        ),

        "uniformity_warning": uniformity_warning

    }

    print(f"Sample count: {result['sample_count']}")

    print(
        f"Duration: {result['duration']:.6f} seconds"
    )

    print(
        f"Median interval: {median_dt * 1000:.6f} ms"
    )

    print(
        f"Mean interval: {mean_dt * 1000:.6f} ms"
    )

    print(
        f"Interval standard deviation: {std_dt * 1000:.6f} ms"
    )

    print(
        f"Minimum interval: {min_dt * 1000:.6f} ms"
    )

    print(
        f"Maximum interval: {max_dt * 1000:.6f} ms"
    )

    print(
        f"Estimated rate: {sample_rate:.4f} Hz"
    )

    print(
        f"Intervals below 10 ms: "
        f"{result['intervals_below_10ms']}"
    )

    print(
        f"Intervals above 30 ms: "
        f"{result['intervals_above_30ms']}"
    )

    if uniformity_warning:

        print(
            "\nWARNING: Timestamp irregularity exceeds "
            "the configured 5% screening threshold."
        )

        print(
            "Allan deviation will be marked PROVISIONAL."
        )

    return result, dt


# ====================================================================
# 5. SENSOR STATISTICS
# ====================================================================

def calculate_statistics(df, columns):

    results = []

    for column in columns:

        x = df[column].to_numpy()

        results.append({

            "axis": column,

            "mean": np.mean(x),

            "std_sample": np.std(
                x,
                ddof=1
            ),

            "median": np.median(x),

            "minimum": np.min(x),

            "maximum": np.max(x),

            "rms": np.sqrt(
                np.mean(x ** 2)
            )

        })

    return pd.DataFrame(results)


# ====================================================================
# 6. QUANTIZATION-AWARE GYROSCOPE SCREENING
# ====================================================================

def quantization_step(x):

    unique_values = np.unique(
        np.round(x, 9)
    )

    differences = np.diff(
        unique_values
    )

    differences = differences[
        differences > 1e-8
    ]

    if len(differences) == 0:

        return 0.0

    return float(
        np.min(differences)
    )


def detect_gyro_deviations(df):

    print("\n[3/8] Gyroscope deviation screening...")

    results = []

    thresholds = {}

    for axis in ["X", "Y", "Z"]:

        column = f"gyro_{axis.lower()}"

        x = df[column].to_numpy()

        median = np.median(x)

        mad = np.median(
            np.abs(x - median)
        )

        robust_sigma = 1.4826 * mad

        q_step = quantization_step(x)

        threshold = max(
            6.0 * robust_sigma,
            5.0 * q_step
        )

        thresholds[axis] = threshold

        indices = np.where(
            np.abs(x - median) > threshold
        )[0]

        for index in indices:

            results.append({

                "sample_index": int(index),

                "elapsed_time_s": float(
                    df["elapsed_time"].iloc[index]
                ),

                "axis": axis,

                "gyro_value_rad_s": float(
                    x[index]
                ),

                "median_rad_s": float(median),

                "threshold_rad_s": float(
                    threshold
                )

            })

        print(
            f"Gyro {axis}: "
            f"{len(indices)} screening flags"
        )

    return pd.DataFrame(results), thresholds


# ====================================================================
# 7. OVERLAPPING ALLAN DEVIATION
# ====================================================================

def overlapping_allan_deviation(
    data,
    sample_period
):

    data = np.asarray(
        data,
        dtype=float
    )

    if len(data) < 100:

        raise ValueError(
            "Insufficient data for Allan analysis."
        )

    if not np.all(np.isfinite(data)):

        raise ValueError(
            "Non-finite sensor values detected."
        )

    n = len(data)

    m_values = np.unique(

        np.maximum(

            1,

            np.logspace(

                0,

                np.log10(
                    max(2, n // 10)
                ),

                60

            ).astype(int)

        )

    )

    cumulative = np.concatenate(

        ([0.0], np.cumsum(data))

    )

    tau_values = []

    adev_values = []

    cluster_counts = []

    for m in m_values:

        starts = np.arange(
            0,
            n - 2 * m + 1
        )

        if len(starts) < MIN_OVERLAPPING_TERMS:

            continue

        mean_1 = (

            cumulative[starts + m]
            - cumulative[starts]

        ) / m

        mean_2 = (

            cumulative[starts + 2 * m]
            - cumulative[starts + m]

        ) / m

        differences = mean_2 - mean_1

        allan_variance = (

            0.5
            * np.mean(differences ** 2)

        )

        allan_deviation = np.sqrt(
            allan_variance
        )

        tau = m * sample_period

        tau_values.append(tau)

        adev_values.append(
            allan_deviation
        )

        cluster_counts.append(
            len(starts)
        )

    return pd.DataFrame({

        "tau_seconds": tau_values,

        "allan_deviation": adev_values,

        "overlapping_terms": cluster_counts

    })


# ====================================================================
# 8. TIME SERIES PLOTS
# ====================================================================

def plot_timeseries(
    df,
    columns,
    title,
    ylabel,
    filename
):

    fig, ax = plt.subplots(
        figsize=(12, 5)
    )

    for column in columns:

        ax.plot(

            df["elapsed_time"],

            df[column],

            linewidth=0.7,

            label=column

        )

    ax.set_title(title)

    ax.set_xlabel(
        "Elapsed time (seconds)"
    )

    ax.set_ylabel(ylabel)

    ax.grid(
        True,
        alpha=0.3
    )

    ax.legend()

    fig.tight_layout()

    fig.savefig(

        os.path.join(
            OUTPUT_DIR,
            filename
        ),

        dpi=180

    )

    plt.close(fig)


# ====================================================================
# 9. ALLAN DEVIATION PLOTS
# ====================================================================

def plot_allan(
    results,
    title,
    ylabel,
    filename
):

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    for axis, result in results.items():

        ax.loglog(

            result["tau_seconds"],

            result["allan_deviation"],

            marker="o",

            markersize=3,

            linewidth=1.2,

            label=axis

        )

    ax.set_title(title)

    ax.set_xlabel(
        "Averaging time tau (seconds)"
    )

    ax.set_ylabel(ylabel)

    ax.grid(
        True,
        which="both",
        alpha=0.3
    )

    ax.legend()

    fig.tight_layout()

    fig.savefig(

        os.path.join(
            OUTPUT_DIR,
            filename
        ),

        dpi=180

    )

    plt.close(fig)


# ====================================================================
# 10. TIMESTAMP DISTRIBUTION PLOT
# ====================================================================

def plot_timestamp_intervals(dt):

    fig, ax = plt.subplots(
        figsize=(10, 5)
    )

    ax.hist(
        dt * 1000,
        bins=45
    )

    ax.axvline(

        np.median(dt) * 1000,

        linestyle="--",

        label="Median interval"

    )

    ax.set_title(
        "IMU Header Timestamp Interval Distribution"
    )

    ax.set_xlabel(
        "Interval (milliseconds)"
    )

    ax.set_ylabel("Count")

    ax.grid(
        True,
        alpha=0.3
    )

    ax.legend()

    fig.tight_layout()

    fig.savefig(

        os.path.join(
            OUTPUT_DIR,
            "timestamp_intervals.png"
        ),

        dpi=180

    )

    plt.close(fig)


# ====================================================================
# 11. SAVE SUMMARY
# ====================================================================

def save_summary(
    timing,
    gyro_stats,
    accel_stats,
    outliers
):

    path = os.path.join(
        OUTPUT_DIR,
        "analysis_summary.txt"
    )

    with open(path, "w") as f:

        f.write(
            "SM-C.3 STRIX IMU ANALYSIS\n"
        )

        f.write(
            "========================\n\n"
        )

        for key, value in timing.items():

            f.write(
                f"{key}: {value}\n"
            )

        f.write(
            "\nGYROSCOPE STATISTICS\n"
        )

        f.write(
            gyro_stats.to_string(index=False)
        )

        f.write(
            "\n\nACCELEROMETER STATISTICS\n"
        )

        f.write(
            accel_stats.to_string(index=False)
        )

        f.write(
            "\n\nGYROSCOPE SCREENING FLAGS\n"
        )

        if outliers.empty:

            f.write(
                "No samples exceeded screening thresholds.\n"
            )

        else:

            f.write(
                outliers.groupby("axis").size().to_string()
            )

        f.write(

            "\n\nALLAN DEVIATION STATUS\n"

        )

        if timing["uniformity_warning"]:

            f.write(
                "PROVISIONAL: Timestamp irregularity "
                "exceeds the configured threshold.\n"
            )

        else:

            f.write(
                "Preliminary: Nominal-period calculation. "
                "Uniform sampling still requires validation.\n"
            )

        f.write(

            "\nCalibration parameters have not been changed.\n"

        )


# ====================================================================
# 12. MAIN
# ====================================================================

def main():

    global OUTPUT_DIR

    parser = argparse.ArgumentParser(

        description=(
            "SM-C.3 Strix R0.1 IMU analysis"
        )

    )

    parser.add_argument(

        "--bag",

        default=DEFAULT_BAG,

        help="ROS 2 SQLite bag path"

    )

    parser.add_argument(

        "--output",

        default=DEFAULT_OUTPUT_DIR,

        help="Analysis output directory"

    )

    args = parser.parse_args()

    OUTPUT_DIR = os.path.abspath(
        args.output
    )

    os.makedirs(
        OUTPUT_DIR,
        exist_ok=True
    )

    print("\n========================================")

    print(
        "SM-C.3 STRIX R0.1 IMU ANALYSIS"
    )

    print("========================================")

    print("\nInput:", args.bag)

    print("Output:", OUTPUT_DIR)

    # Load data.
    df = load_rosbag(
        args.bag
    )

    # Timestamp analysis.
    timing, dt = analyze_timestamps(
        df
    )

    # Define sensor channels.
    gyro_columns = [
        "gyro_x",
        "gyro_y",
        "gyro_z"
    ]

    accel_columns = [
        "accel_x",
        "accel_y",
        "accel_z"
    ]

    # Statistics.
    print("\n[3/8] Calculating sensor statistics...")

    gyro_stats = calculate_statistics(
        df,
        gyro_columns
    )

    accel_stats = calculate_statistics(
        df,
        accel_columns
    )

    gyro_stats.to_csv(

        os.path.join(
            OUTPUT_DIR,
            "gyro_statistics.csv"
        ),

        index=False

    )

    accel_stats.to_csv(

        os.path.join(
            OUTPUT_DIR,
            "accel_statistics.csv"
        ),

        index=False

    )

    # Time series.
    print("\n[4/8] Generating time series plots...")

    plot_timeseries(

        df,

        gyro_columns,

        "Strix R0.1 Gyroscope",

        "Angular velocity (rad/s)",

        "gyro_timeseries.png"

    )

    plot_timeseries(

        df,

        accel_columns,

        "Strix R0.1 Accelerometer",

        "Specific force (m/s^2)",

        "accel_timeseries.png"

    )

    # Gyroscope screening.
    print("\n[5/8] Screening gyroscope deviations...")

    outliers, thresholds = detect_gyro_deviations(
        df
    )

    outliers.to_csv(

        os.path.join(
            OUTPUT_DIR,
            "gyro_outlier_locations.csv"
        ),

        index=False

    )

    # Timestamp plot.
    plot_timestamp_intervals(
        dt
    )

    # Allan analysis.
    print("\n[6/8] Calculating Allan deviation...")

    sample_period = timing["median_dt"]

    gyro_results = {}

    accel_results = {}

    for axis in gyro_columns:

        gyro_results[axis] = (
            overlapping_allan_deviation(

                df[axis].to_numpy(),

                sample_period

            )
        )

    for axis in accel_columns:

        accel_results[axis] = (
            overlapping_allan_deviation(

                df[axis].to_numpy(),

                sample_period

            )
        )

    # Export Allan CSV files.
    print("\n[7/8] Exporting Allan results...")

    gyro_csv = pd.concat(

        [

            result.assign(axis=axis)

            for axis, result in gyro_results.items()

        ],

        ignore_index=True

    )

    accel_csv = pd.concat(

        [

            result.assign(axis=axis)

            for axis, result in accel_results.items()

        ],

        ignore_index=True

    )

    gyro_csv.to_csv(

        os.path.join(
            OUTPUT_DIR,
            "gyro_allan.csv"
        ),

        index=False

    )

    accel_csv.to_csv(

        os.path.join(
            OUTPUT_DIR,
            "accel_allan.csv"
        ),

        index=False

    )

    # Allan plots.
    plot_allan(

        gyro_results,

        "Gyroscope Overlapping Allan Deviation",

        "Allan deviation (rad/s)",

        "gyro_allan_deviation.png"

    )

    plot_allan(

        accel_results,

        "Accelerometer Overlapping Allan Deviation",

        "Allan deviation (m/s^2)",

        "accel_allan_deviation.png"

    )

    # Summary.
    print("\n[8/8] Saving analysis summary...")

    save_summary(

        timing,

        gyro_stats,

        accel_stats,

        outliers

    )

    print("\n========================================")

    print("ANALYSIS COMPLETED")

    print("========================================")

    print("\nGyroscope statistics:")

    print(
        gyro_stats.to_string(index=False)
    )

    print("\nAccelerometer statistics:")

    print(
        accel_stats.to_string(index=False)
    )

    print("\nAllan analysis status:")

    print(
        "PROVISIONAL"
        if timing["uniformity_warning"]
        else "PRELIMINARY"
    )

    print("\nOutput directory:")

    print(OUTPUT_DIR)

    print("\nNo flight-controller calibration parameters changed.")


# ====================================================================
# ENTRY POINT
# ====================================================================

if __name__ == "__main__":

    try:

        main()

    except Exception as error:

        print(
            "\nERROR:",
            error,
            file=sys.stderr
        )

        traceback.print_exc()

        sys.exit(1)
