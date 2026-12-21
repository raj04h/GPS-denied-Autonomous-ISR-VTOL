import sys
import time
import rclpy
import cv2

from collections import deque

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QApplication, QSizePolicy

from uspv_node.gui.dashboard import USPVWindow
from uspv_node.gui.attitude_widget import AttitudeWidget
from uspv_node.gui.lidar_widget import LiDARWidget
from uspv_node.gui.health_widget import HealthWidget

from uspv_node.sensors.rgb_subscriber import RGBSubscriber
from uspv_node.sensors.depth_subscriber import DepthSubscriber
from uspv_node.sensors.imu_subscriber import IMUSubscriber
from uspv_node.sensors.lidar_subscriber import LiDARSubscriber
from uspv_node.sensors.health_subscriber import HealthSubscriber


class LiveDashboard(USPVWindow):

    def __init__(self):
        super().__init__()

        # Image panel configuration

        self.rgb_label.setSizePolicy(
            QSizePolicy.Ignored,
            QSizePolicy.Ignored
        )

        self.depth_label.setSizePolicy(
            QSizePolicy.Ignored,
            QSizePolicy.Ignored
        )

        # Display orientation configuration

        self.rotate_display_180 = True

        # Initialize ROS 2 subscribers

        self.rgb_node = RGBSubscriber()
        self.depth_node = DepthSubscriber()
        self.imu_node = IMUSubscriber()
        self.lidar_node = LiDARSubscriber()
        self.health_node = HealthSubscriber()

        self.sensor_nodes = [
            self.rgb_node,
            self.depth_node,
            self.imu_node,
            self.lidar_node,
            self.health_node
        ]

        # Artificial horizon widget

        self.attitude_widget = AttitudeWidget()

        self.imu_panel.layout().replaceWidget(
            self.imu_label,
            self.attitude_widget
        )

        self.imu_label.hide()

        # LiDAR widget

        self.lidar_widget = LiDARWidget()

        self.lidar_panel.layout().replaceWidget(
            self.lidar_label,
            self.lidar_widget
        )

        self.lidar_label.hide()

        # Sensor health widget

        self.health_widget = HealthWidget()

        self.health_panel.layout().replaceWidget(
            self.health_label,
            self.health_widget
        )

        self.health_label.hide()

        # Frame and message tracking

        self.last_rgb_frame = 0
        self.last_depth_frame = 0
        self.last_imu_message = 0
        self.last_lidar_message = 0

        # Local sensor reception status

        self.rgb_status = "WAITING"
        self.depth_status = "WAITING"
        self.imu_status = "WAITING"
        self.lidar_status = "WAITING"

        # Attitude reception frequency

        self.imu_arrival_times = deque(maxlen=40)
        self.imu_rate_hz = None

        # Visualization refresh timer
        # Approximately 30 FPS target

        self.timer = QTimer(self)

        self.timer.timeout.connect(
            self.update_dashboard
        )

        self.timer.start(33)

        # Sensor health refresh timer
        # 2 Hz display refresh

        self.health_timer = QTimer(self)

        self.health_timer.timeout.connect(
            self.update_health
        )

        self.health_timer.start(500)

    # Main dashboard update

    def update_dashboard(self):

        if not rclpy.ok():
            self.close()
            return

        # Process ROS 2 callbacks
        for node in self.sensor_nodes:

            rclpy.spin_once(
                node,
                timeout_sec=0.0
            )

        # Update visualization panels
        self.update_rgb()
        self.update_depth()
        self.update_imu()
        self.update_lidar()

    # Common RGB and Depth rendering

    def render_frame(self, frame, label):

        if frame is None:
            return

        # Display-only orientation correction.
        # Raw ROS 2 sensor messages remain unchanged.

        if self.rotate_display_180:

            frame = cv2.rotate(
                frame,
                cv2.ROTATE_180
            )

        height, width, channels = frame.shape

        image = QImage(
            frame.data,
            width,
            height,
            frame.strides[0],
            QImage.Format_RGB888
        ).copy()

        pixmap = QPixmap.fromImage(image)

        label.setPixmap(
            pixmap.scaled(
                label.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )

    # RGB camera visualization

    def update_rgb(self):

        frame = self.rgb_node.latest_frame

        if frame is None:

            self.rgb_status = "WAITING"
            return

        age = (
            time.monotonic()
            - self.rgb_node.last_frame_time
        )

        if age > 1.0:

            self.rgb_label.clear()

            self.rgb_label.setText(
                "RGB DATA STALE"
            )

            self.rgb_status = "STALE"
            return

        if self.last_rgb_frame != self.rgb_node.frame_count:

            self.render_frame(
                frame,
                self.rgb_label
            )

            self.last_rgb_frame = (
                self.rgb_node.frame_count
            )

        self.rgb_status = "RECEIVING"

    # Depth map visualization

    def update_depth(self):

        frame = self.depth_node.latest_frame

        if frame is None:

            self.depth_status = "WAITING"
            return

        age = (
            time.monotonic()
            - self.depth_node.last_frame_time
        )

        if age > 1.0:

            self.depth_label.clear()

            self.depth_label.setText(
                "DEPTH DATA STALE"
            )

            self.depth_status = "STALE"
            return

        if self.last_depth_frame != self.depth_node.frame_count:

            self.render_frame(
                frame,
                self.depth_label
            )

            self.last_depth_frame = (
                self.depth_node.frame_count
            )

        self.depth_status = "RECEIVING"

    # FCU attitude visualization

    def update_imu(self):

        if self.imu_node.last_message_time is None:

            self.imu_status = "WAITING"

            self.attitude_widget.set_status(
                "WAITING"
            )

            return

        if not self.imu_node.is_fresh():

            self.imu_status = "STALE"

            self.attitude_widget.set_status(
                "STALE"
            )

            self.imu_arrival_times.clear()
            self.imu_rate_hz = None

            return

        if self.last_imu_message != self.imu_node.message_count:

            self.attitude_widget.set_attitude(
                self.imu_node.roll,
                self.imu_node.pitch,
                self.imu_node.yaw
            )

            self.last_imu_message = (
                self.imu_node.message_count
            )

            # Calculate local attitude reception rate

            self.imu_arrival_times.append(
                self.imu_node.last_message_time
            )

            if len(self.imu_arrival_times) >= 2:

                elapsed = (
                    self.imu_arrival_times[-1]
                    - self.imu_arrival_times[0]
                )

                if elapsed > 0:

                    self.imu_rate_hz = (
                        len(self.imu_arrival_times) - 1
                    ) / elapsed

        self.imu_status = "RECEIVING"

    # 2D LiDAR visualization

    def update_lidar(self):

        if self.lidar_node.last_message_time is None:

            self.lidar_status = "WAITING"

            self.lidar_widget.set_status(
                "WAITING"
            )

            return

        if not self.lidar_node.is_fresh():

            self.lidar_status = "STALE"

            self.lidar_widget.set_status(
                "STALE"
            )

            return

        if self.last_lidar_message != self.lidar_node.message_count:

            self.lidar_widget.set_scan(
                self.lidar_node.points,
                self.lidar_node.scan_rate_hz,
                self.lidar_node.nearest_distance,
                self.lidar_node.valid_points,
                self.lidar_node.total_points
            )

            self.last_lidar_message = (
                self.lidar_node.message_count
            )

        self.lidar_status = "RECEIVING"

    # Sensor health visualization

    def update_health(self):

        # Actual Sensor Management health

        overall_status = (
            self.health_node.get_overall_status()
        )

        self.health_widget.update_health(
            overall_status,
            self.health_node.streams
        )

        now = time.monotonic()

        # Local attitude reception age

        imu_age = None

        if self.imu_node.last_message_time is not None:

            imu_age = (
                now
                - self.imu_node.last_message_time
            )

        self.health_widget.update_attitude(
            status=self.imu_status,
            rate=(
                self.imu_rate_hz
                if self.imu_status == "RECEIVING"
                else None
            ),
            age=imu_age
        )

        # Local LiDAR reception age

        lidar_age = None

        if self.lidar_node.last_message_time is not None:

            lidar_age = (
                now
                - self.lidar_node.last_message_time
            )

        self.health_widget.update_lidar(
            status=self.lidar_status,
            rate=(
                self.lidar_node.scan_rate_hz
                if self.lidar_status == "RECEIVING"
                else None
            ),
            age=lidar_age
        )

    # Graceful shutdown

    def closeEvent(self, event):

        self.timer.stop()
        self.health_timer.stop()

        for node in self.sensor_nodes:
            node.destroy_node()

        super().closeEvent(event)


# Application entry point

def main():

    rclpy.init()

    app = QApplication(sys.argv)

    window = LiveDashboard()
    window.show()

    result = app.exec_()

    if rclpy.ok():
        rclpy.shutdown()

    sys.exit(result)


if __name__ == "__main__":
    main()