
import time
import math
import numpy as np

from collections import deque

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan


class LiDARSubscriber(Node):

    def __init__(self):
        super().__init__('uspv_lidar_subscriber')

        self.points = np.empty(
            (0, 2),
            dtype=np.float32
        )

        self.frame_id = None

        self.last_message_time = None
        self.message_count = 0

        self.total_points = 0
        self.valid_points = 0

        self.nearest_distance = None

        self.range_min = 0.0
        self.range_max = 0.0

        self.scan_time = 0.0
        self.scan_rate_hz = 0.0

        self.arrival_times = deque(maxlen=30)

        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            qos_profile_sensor_data
        )

    def scan_callback(self, msg):

        try:

            if msg.header.frame_id != 'laser':
                return

            if not all(math.isfinite(v) for v in (
                msg.angle_min,
                msg.angle_increment,
                msg.range_min,
                msg.range_max
            )):
                return

            if (
                msg.angle_increment == 0
                or msg.range_min < 0
                or msg.range_max <= msg.range_min
            ):
                return

            # Convert ROS ranges into NumPy array
            ranges = np.asarray(
                msg.ranges,
                dtype=np.float32
            )

            # Generate corresponding scan angles
            angles = (
                msg.angle_min
                + np.arange(
                    ranges.size,
                    dtype=np.float32
                ) * msg.angle_increment
            )

            # Remove invalid range measurements
            valid = (
                np.isfinite(ranges)
                & (ranges > 0)
                & (ranges >= msg.range_min)
                & (ranges <= msg.range_max)
            )

            valid_ranges = ranges[valid]
            valid_angles = angles[valid]

            # Polar to Cartesian conversion
            x = valid_ranges * np.cos(valid_angles)
            y = valid_ranges * np.sin(valid_angles)

            self.points = np.column_stack(
                (x, y)
            ).astype(np.float32)

            # Scan statistics
            self.total_points = ranges.size
            self.valid_points = valid_ranges.size

            if self.valid_points > 0:

                self.nearest_distance = float(
                    np.min(valid_ranges)
                )

            else:

                self.nearest_distance = None

            self.frame_id = msg.header.frame_id

            self.range_min = msg.range_min
            self.range_max = msg.range_max

            self.scan_time = msg.scan_time

            # Local message reception frequency
            now = time.monotonic()

            self.arrival_times.append(now)

            if len(self.arrival_times) >= 2:

                elapsed = (
                    self.arrival_times[-1]
                    - self.arrival_times[0]
                )

                if elapsed > 0:

                    self.scan_rate_hz = (
                        len(self.arrival_times) - 1
                    ) / elapsed

            self.last_message_time = now
            self.message_count += 1

        except Exception as error:

            self.get_logger().error(str(error))

    def is_fresh(self, timeout_s=1.0):

        if self.last_message_time is None:
            return False

        age = (
            time.monotonic()
            - self.last_message_time
        )

        return age <= timeout_s
