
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
CAPTURE_SECONDS = 5

TESTS = [
    "GX_POSITIVE",
    "GX_NEGATIVE",
    "GY_POSITIVE",
    "GY_NEGATIVE",
    "GZ_POSITIVE",
    "GZ_NEGATIVE",
]


class IMURecorder(Node):

    def __init__(self):
        super().__init__("imu_axis_mapping_test")

        self.active = False
        self.label = ""
        self.rows = []
        self.lock = threading.Lock()

        self.sub = self.create_subscription(
            Imu,
            TOPIC,
            self.callback,
            qos_profile_sensor_data
        )

    def callback(self, msg):

        if not self.active:
            return

        row = {
            "test": self.label,
            "sec": msg.header.stamp.sec,
            "nanosec": msg.header.stamp.nanosec,
            "frame_id": msg.header.frame_id,

            "ax": msg.linear_acceleration.x,
            "ay": msg.linear_acceleration.y,
            "az": msg.linear_acceleration.z,

            "gx": msg.angular_velocity.x,
            "gy": msg.angular_velocity.y,
            "gz": msg.angular_velocity.z,
        }

        with self.lock:
            self.rows.append(row)


def main():

    rclpy.init()
    node = IMURecorder()

    thread = threading.Thread(
        target=rclpy.spin,
        args=(node,),
        daemon=True
    )
    thread.start()

    filename = (
        "imu_axis_mapping_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
        + ".csv"
    )

    all_rows = []

    try:

        print("\nSTRIX H7 IMU AXIS MAPPING TEST")
        print("Topic:", TOPIC)

        time.sleep(2)

        for test in TESTS:

            print("\n--------------------------------")
            print("Test:", test)

            input(
                "Keep board stationary, then press ENTER "
                "to begin the movement..."
            )

            with node.lock:
                node.rows = []
                node.label = test
                node.active = True

            print("Capture active for 5 seconds.")
            print("Perform the specified single-axis rotation.")

            time.sleep(CAPTURE_SECONDS)

            with node.lock:
                node.active = False
                samples = list(node.rows)

            all_rows.extend(samples)

            print("Samples:", len(samples))

            if len(samples) < 20:
                print("WARNING: insufficient samples.")

        if all_rows:

            fields = list(all_rows[0].keys())

            with open(filename, "w", newline="") as f:

                writer = csv.DictWriter(
                    f,
                    fieldnames=fields
                )

                writer.writeheader()
                writer.writerows(all_rows)

            print("\nSaved:", filename)

    except KeyboardInterrupt:
        print("Interrupted.")

    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
