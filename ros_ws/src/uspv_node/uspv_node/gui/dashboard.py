import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QFrame,
    QVBoxLayout,
    QGridLayout,
)


class USPVWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "USPV - Unified Sensor & Perception Visualization"
        )
        self.resize(1280, 800)
        self.init_ui()

    def create_panel(self, title, message):

        panel = QFrame()
        panel.setObjectName("sensorPanel")

        layout = QVBoxLayout(panel)

        heading = QLabel(title)
        heading.setObjectName("panelTitle")

        content = QLabel(message)
        content.setAlignment(Qt.AlignCenter)
        content.setWordWrap(True)
        content.setObjectName("panelContent")

        layout.addWidget(heading)
        layout.addWidget(content, 1)

        return panel, content

    def init_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)

        header = QLabel(
            "USPV | UAV SENSOR & PERCEPTION SYSTEM"
        )
        header.setObjectName("header")
        main_layout.addWidget(header)

        grid = QGridLayout()
        grid.setSpacing(10)

        self.rgb_panel, self.rgb_label = self.create_panel(
            "01 / RGB CAMERA",
            "AWAITING RGB DATA"
        )

        self.depth_panel, self.depth_label = self.create_panel(
            "02 / DEPTH MAP",
            "AWAITING DEPTH DATA"
        )

        self.imu_panel, self.imu_label = self.create_panel(
            "03 / FCU ATTITUDE",
            "ROLL: --\nPITCH: --\nYAW: --"
        )

        self.lidar_panel, self.lidar_label = self.create_panel(
            "04 / 2D LIDAR",
            "AWAITING LASER SCAN"
        )

        self.health_panel, self.health_label = self.create_panel(
            "05 / SENSOR HEALTH",
            "RGB: WAITING\n"
            "DEPTH: WAITING\n"
            "IMU: WAITING\n"
            "LIDAR: WAITING"
        )

        grid.addWidget(self.rgb_panel, 0, 0, 2, 2)
        grid.addWidget(self.depth_panel, 0, 2)
        grid.addWidget(self.imu_panel, 1, 2)
        grid.addWidget(self.lidar_panel, 2, 0)
        grid.addWidget(self.health_panel, 2, 1, 1, 2)

        for col in range(3):
            grid.setColumnStretch(col, 1)

        for row in range(3):
            grid.setRowStretch(row, 2)

        main_layout.addLayout(grid, 1)

        footer = QLabel(
            "USPV V0.1 | READ-ONLY | "
            "TF CALIBRATION: UNVERIFIED"
        )
        footer.setObjectName("footer")
        main_layout.addWidget(footer)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #0b1119;
                color: #cbd5e1;
                font-family: Monospace;
            }

            QFrame#sensorPanel {
                background-color: #111c28;
                border: 1px solid #344454;
                border-radius: 6px;
            }

            QLabel#header {
                color: #38bdf8;
                font-size: 23px;
                font-weight: bold;
                padding: 12px;
            }

            QLabel#panelTitle {
                color: #38bdf8;
                font-size: 15px;
                font-weight: bold;
                padding: 8px;
                border-bottom: 1px solid #344454;
            }

            QLabel#panelContent {
                color: #94a3b8;
                font-size: 16px;
                padding: 10px;
            }

            QLabel#footer {
                color: #fbbf24;
                font-size: 12px;
                padding: 8px;
            }
        """)


def main():
    app = QApplication(sys.argv)
    window = USPVWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
