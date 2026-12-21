
import time
import math

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from geometry_msgs.msg import Vector3Stamped


class IMUSubscriber(Node):

    def __init__(self):
        super().__init__('uspv_imu_subscriber')

        self.roll = 0.0
        self.pitch = 0.0
        self.yaw = 0.0

        self.frame_id = None
        self.last_message_time = None
        self.message_count = 0

        self.subscription = self.create_subscription(
            Vector3Stamped,
            '/uas1/imu/euler',
            self.imu_callback,
            qos_profile_sensor_data
        )

    def imu_callback(self, msg):

        values = (
            msg.vector.x,
            msg.vector.y,
            msg.vector.z
        )

        if not all(math.isfinite(v) for v in values):
            return

        if msg.header.frame_id != 'aircraft':
            return

        # Convert radians to degrees
        self.roll = math.degrees(msg.vector.x)
        self.pitch = math.degrees(msg.vector.y)
        self.yaw = math.degrees(msg.vector.z)

        self.frame_id = msg.header.frame_id

        self.last_message_time = time.monotonic()
        self.message_count += 1

    def is_fresh(self, timeout_s=1.0):

        if self.last_message_time is None:
            return False

        age = time.monotonic() - self.last_message_time

        return age <= timeout_s
