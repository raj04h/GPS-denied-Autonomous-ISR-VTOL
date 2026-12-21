import time
import cv2
import numpy as np

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class DepthSubscriber(Node):

    def __init__(self):
        super().__init__('uspv_depth_subscriber')

        self.bridge = CvBridge()
        self.latest_frame = None
        self.last_frame_time = None
        self.frame_count = 0

        self.min_depth_mm = 300
        self.max_depth_mm = 6000

        self.subscription = self.create_subscription(
            Image,
            '/camera/camera/depth/image_rect_raw',
            self.depth_callback,
            qos_profile_sensor_data
        )

    def depth_callback(self, msg):

        try:
            if msg.encoding != '16UC1':
                return

            depth = self.bridge.imgmsg_to_cv2(
                msg,
                desired_encoding='passthrough'
            )

            valid = depth > 0

            normalized = np.clip(
                (depth.astype(np.float32) - self.min_depth_mm)
                / (self.max_depth_mm - self.min_depth_mm),
                0.0,
                1.0
            )

            depth_8bit = (
                (1.0 - normalized) * 255
            ).astype(np.uint8)

            colored = cv2.applyColorMap(
                depth_8bit,
                cv2.COLORMAP_JET
            )

            colored[~valid] = 0

            self.latest_frame = cv2.cvtColor(
                colored,
                cv2.COLOR_BGR2RGB
            )

            self.last_frame_time = time.monotonic()
            self.frame_count += 1

        except Exception as error:
            self.get_logger().error(str(error))