import time
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class RGBSubscriber(Node):

    def __init__(self):
        super().__init__('uspv_rgb_subscriber')
        self.bridge = CvBridge()
        self.latest_frame = None
        self.last_frame_time = None
        self.frame_count = 0

        self.subscription = self.create_subscription(
            Image,
            '/camera/camera/color/image_raw',
            self.image_callback,
            qos_profile_sensor_data
        )

    def image_callback(self, msg):
        try:
            self.latest_frame = self.bridge.imgmsg_to_cv2(
                msg, desired_encoding='rgb8'
            )
            self.last_frame_time = time.monotonic()
            self.frame_count += 1
        except Exception as error:
            self.get_logger().error(str(error))
