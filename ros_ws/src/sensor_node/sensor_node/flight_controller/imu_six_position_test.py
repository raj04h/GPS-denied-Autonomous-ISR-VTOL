
#!/usr/bin/env python3

import csv
import time
import threading
import statistics
from datetime import datetime

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu


TOPIC = "/uas1/mavros/imu/data_raw"
DURATION = 5.0

POSES = [
    "X_PLUS",
    "X_MINUS",
    "Y_PLUS",
    "Y_MINUS",
    "Z_PLUS",
    "Z_MINUS",
]


class IMUCapture(Node):
    def __init__(self):
        super().__init__("imu_six_position_test")

        self.capturing = False
        self.current_pose = ""
        self.samples = []
        self.lock = threading.Lock()

        self.subscription = self.create_subscription(
            Imu,
            TOPIC,
            self.callback,
            qos_profile_sensor_data
        )

    def callback(self, msg):
        if not self.capturing:
            return

        sample = {
            "pose": self.current_pose,
            "stamp_sec": msg.header.stamp.sec,
            "stamp_nanosec": msg.header.stamp.nanosec,
            "elapsed": time.monotonic(),
            "ax": msg.linear_acceleration.x,
            "ay": msg.linear_acceleration.y,
            "az": msg.linear_acceleration.z,
        }

        with self.lock:
            self.samples.append(sample)


def main():
    rclpy.init()
    node = IMUCapture()

    executor_thread = threading.Thread(
        target=rclpy.spin,
        args=(node,),
        daemon=True
    )
    executor_thread.start()

    filename = (
        "imu_six_position_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + ".csv"
    )

    results = []

    try:
        print("\nIMU SIX-POSITION TEST")
        print("Topic:", TOPIC)
        print("Capture duration:", DURATION, "seconds")

        time.sleep(1.0)

        for pose in POSES:
            input(
                f"\nPlace board in {pose} orientation, "
                "keep it stationary, then press ENTER..."
            )

            with node.lock:
                node.samples = []
                node.current_pose = pose
                node.capturing = True

            print(f"Capturing {pose} for 5 seconds...")
            time.sleep(DURATION)

            with node.lock:
                node.capturing = False
                samples = list(node.samples)

            if len(samples) < 20:
                print(
                    f"WARNING: Only {len(samples)} samples "
                    "received. Check the topic and repeat this pose."
                )
                continue

            means = {
                axis: statistics.mean(s[axis] for s in samples)
                for axis in ("ax", "ay", "az")
            }

            magnitude = (
                means["ax"]**2
                + means["ay"]**2
                + means["az"]**2
            ) ** 0.5

            results.append(samples)

            print(
                f"{pose}: N={len(samples)}, "
                f"X={means['ax']:.4f}, "
                f"Y={means['ay']:.4f}, "
                f"Z={means['az']:.4f}, "
                f"|a|={magnitude:.4f} m/s^2"
            )

        with open(filename, "w", newline="") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "pose", "stamp_sec", "stamp_nanosec",
                    "elapsed", "ax", "ay", "az"
                ]
            )
            writer.writeheader()

            for group in results:
                writer.writerows(group)

        print("\nTest completed.")
        print("Saved:", filename)

    except KeyboardInterrupt:
        print("\nTest interrupted.")

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

