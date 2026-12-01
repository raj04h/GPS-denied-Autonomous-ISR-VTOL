
#!/usr/bin/env python3
import csv
import time
import threading
from datetime import datetime

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu

TOPIC = "/uas1/mavros/imu/data_raw"
OUTPUT = "smc3_axis_reference_final.csv"

TRIALS = [
    ("B0", "BASELINE", 10),
    ("R1", "+X", 15),
    ("R2", "-X", 15),
    ("R3", "+Y", 15),
    ("R4", "-Y", 15),
    ("R5", "+Z", 15),
    ("R6", "-Z", 15),
    ("B1", "FINAL_BASELINE", 10),
]


class Capture(Node):
    def __init__(self):
        super().__init__("smc3_axis_capture")
        self.lock = threading.Lock()
        self.phase = "B0:BASELINE"
        self.phase_start = time.monotonic()
        self.count = 0
        self.last_ros_ns = None
        self.intervals = []

        self.file = open(OUTPUT, "w", newline="")
        self.writer = csv.writer(self.file)
        self.writer.writerow([
            "host_timestamp", "ros_timestamp_ns",
            "phase_id", "physical_rotation",
            "phase_elapsed_s", "motion_window",
            "gyro_x", "gyro_y", "gyro_z",
            "accel_x", "accel_y", "accel_z",
            "frame_id"
        ])

        self.sub = self.create_subscription(
            Imu, TOPIC, self.callback, qos_profile_sensor_data
        )

    def callback(self, msg):
        now = time.monotonic()
        stamp = msg.header.stamp
        ros_ns = stamp.sec * 1_000_000_000 + stamp.nanosec

        with self.lock:
            elapsed = now - self.phase_start
            phase_id, label = self.phase.split(":", 1)

            # Middle five seconds of each rotation trial.
            motion = int(5 <= elapsed < 10 and phase_id.startswith("R"))

            if self.last_ros_ns is not None and ros_ns > self.last_ros_ns:
                self.intervals.append(ros_ns - self.last_ros_ns)
            self.last_ros_ns = ros_ns

            self.writer.writerow([
                datetime.now().isoformat(),
                ros_ns, phase_id, label, round(elapsed, 5),
                motion,
                msg.angular_velocity.x,
                msg.angular_velocity.y,
                msg.angular_velocity.z,
                msg.linear_acceleration.x,
                msg.linear_acceleration.y,
                msg.linear_acceleration.z,
                msg.header.frame_id
            ])
            self.count += 1

            if self.count % 100 == 0:
                self.file.flush()

    def set_phase(self, phase_id, label):
        with self.lock:
            self.phase = f"{phase_id}:{label}"
            self.phase_start = time.monotonic()

    def close(self):
        self.file.flush()
        self.file.close()


def main():
    rclpy.init()
    node = Capture()

    spin = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin.start()

    print("Waiting for at least 100 IMU samples...")
    start = time.monotonic()
    while node.count < 100:
        if time.monotonic() - start > 15:
            print("ERROR: IMU stream unavailable.")
            node.close()
            rclpy.shutdown()
            return
        time.sleep(0.1)

    print("IMU stream detected.")
    print("Keep the board stationary for the initial baseline.")

    try:
        for trial_id, label, duration in TRIALS:
            input(f"\nPrepare {trial_id} ({label}). Press ENTER: ")
            node.set_phase(trial_id, label)

            print(f"{trial_id}: {label} — {duration} seconds")

            for sec in range(duration):
                if trial_id.startswith("R") and sec == 5:
                    print("ROTATE NOW — smooth, single-axis movement.")
                if trial_id.startswith("R") and sec == 10:
                    print("STOP. Hold the board stationary.")

                print(f"\rRemaining: {duration-sec:02d}s",
                      end="", flush=True)
                time.sleep(1)
            print()

    except KeyboardInterrupt:
        print("\nCapture interrupted.")

    finally:
        node.close()
        rclpy.shutdown()
        print("Samples:", node.count)
        print("CSV:", OUTPUT)


if __name__ == "__main__":
    main()
