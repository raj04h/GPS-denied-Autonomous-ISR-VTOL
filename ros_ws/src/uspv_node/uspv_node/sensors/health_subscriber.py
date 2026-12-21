
import time
import json

from rclpy.node import Node

from rclpy.qos import (
    QoSProfile,
    ReliabilityPolicy,
    DurabilityPolicy
)

from std_msgs.msg import String


class HealthSubscriber(Node):

    def __init__(self):
        super().__init__('uspv_health_subscriber')

        self.latest_health = None

        self.overall_status = "WAITING"
        self.streams = {}

        self.last_message_time = None
        self.message_count = 0
        self.invalid_message_count = 0

        qos = QoSProfile(
            depth=5,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE
        )

        self.subscription = self.create_subscription(
            String,
            '/sensor_management/health',
            self.health_callback,
            qos
        )

    def health_callback(self, msg):

        try:

            # Decode JSON health message
            data = json.loads(msg.data)

            if not isinstance(data, dict):
                raise ValueError(
                    "Invalid health message"
                )

            overall = data.get("overall_status")
            streams = data.get("streams")

            if not isinstance(overall, str):
                raise ValueError(
                    "Missing overall status"
                )

            if not isinstance(streams, dict):
                raise ValueError(
                    "Invalid streams structure"
                )

            for name, stream in streams.items():

                if not isinstance(stream, dict):
                    raise ValueError(
                        f"Invalid stream: {name}"
                    )

            # Store latest validated message
            self.latest_health = data

            self.overall_status = overall
            self.streams = streams

            self.last_message_time = time.monotonic()
            self.message_count += 1

        except Exception as error:

            self.invalid_message_count += 1

            self.get_logger().error(
                f"Health message error: {error}"
            )

    def is_fresh(self, timeout_s=3.0):

        if self.last_message_time is None:
            return False

        age = (
            time.monotonic()
            - self.last_message_time
        )

        return age <= timeout_s

    def get_stream(self, name):

        return self.streams.get(name, {})

    def get_overall_status(self):

        if self.last_message_time is None:
            return "WAITING"

        if not self.is_fresh():
            return "STALE"

        return self.overall_status
