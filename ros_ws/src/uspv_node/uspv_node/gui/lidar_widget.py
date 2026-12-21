
import math
import numpy as np

from PyQt5.QtCore import Qt, QRectF, QPointF

from PyQt5.QtGui import (
    QPainter,
    QColor,
    QPen,
    QFont,
    QPainterPath,
    QPolygonF
)

from PyQt5.QtWidgets import QWidget


class LiDARWidget(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.points = np.empty(
            (0, 2),
            dtype=np.float32
        )

        self.status = "WAITING"

        self.scan_rate_hz = 0.0
        self.nearest_distance = None

        self.valid_points = 0
        self.total_points = 0

        self.display_range = 3.0

        self.setMinimumSize(220, 180)

        self.setToolTip(
            "Mouse wheel: change display range"
        )

    def set_scan(
        self,
        points,
        scan_rate_hz,
        nearest_distance,
        valid_points,
        total_points
    ):

        self.points = points

        self.scan_rate_hz = scan_rate_hz
        self.nearest_distance = nearest_distance

        self.valid_points = valid_points
        self.total_points = total_points

        self.status = "RECEIVING"

        self.update()

    def set_status(self, status):

        self.status = status
        self.update()

    def wheelEvent(self, event):

        # Zoom using mouse wheel
        if event.angleDelta().y() > 0:

            self.display_range /= 1.25

        else:

            self.display_range *= 1.25

        self.display_range = max(
            0.25,
            min(16.0, self.display_range)
        )

        self.update()
        event.accept()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.Antialiasing
        )

        painter.fillRect(
            self.rect(),
            QColor("#0d141c")
        )

        width = self.width()
        height = self.height()

        # Waiting or stale scan
        if self.status != "RECEIVING":

            painter.setPen(
                QColor("#94a3b8")
            )

            painter.setFont(
                QFont("Monospace", 10)
            )

            painter.drawText(
                self.rect(),
                Qt.AlignCenter,
                f"LIDAR: {self.status}"
            )

            return

        # Scalable scan geometry
        cx = width / 2
        cy = (height - 48) / 2

        radius = min(
            width * 0.40,
            (height - 70) * 0.46
        )

        if radius <= 0:
            return

        scale = radius / self.display_range

        circle = QRectF(
            cx - radius,
            cy - radius,
            radius * 2,
            radius * 2
        )

        # Metric distance rings
        painter.setFont(
            QFont("Monospace", 8)
        )

        for i in range(1, 4):

            distance = (
                self.display_range * i / 3
            )

            ring_radius = distance * scale

            painter.setPen(
                QPen(
                    QColor("#334155"),
                    1,
                    Qt.DashLine
                )
            )

            painter.drawEllipse(
                QPointF(cx, cy),
                ring_radius,
                ring_radius
            )

            painter.setPen(
                QColor("#94a3b8")
            )

            painter.drawText(
                QPointF(
                    cx + ring_radius - 30,
                    cy - 5
                ),
                f"{distance:.2f}m"
            )

        # Coordinate axes
        painter.setPen(
            QPen(
                QColor("#475569"),
                1,
                Qt.DashLine
            )
        )

        painter.drawLine(
            QPointF(cx, cy - radius),
            QPointF(cx, cy + radius)
        )

        painter.drawLine(
            QPointF(cx - radius, cy),
            QPointF(cx + radius, cy)
        )

        # Axis labels
        painter.setPen(QColor("#ef4444"))

        painter.drawText(
            QRectF(
                cx - 20,
                cy - radius - 17,
                40,
                16
            ),
            Qt.AlignCenter,
            "+X"
        )

        painter.setPen(QColor("#4ade80"))

        painter.drawText(
            QPointF(
                cx - radius - 20,
                cy - 5
            ),
            "+Y"
        )

        painter.setPen(QColor("#94a3b8"))

        painter.drawText(
            QPointF(
                cx + radius + 4,
                cy - 5
            ),
            "-Y"
        )

        painter.drawText(
            QRectF(
                cx - 20,
                cy + radius + 2,
                40,
                16
            ),
            Qt.AlignCenter,
            "-X"
        )

        # Restrict points to circular scan area
        clip = QPainterPath()
        clip.addEllipse(circle)

        painter.save()
        painter.setClipPath(clip)

        # Draw valid scan points
        painter.setPen(
            QPen(QColor("#38bdf8"), 2)
        )

        screen_points = []

        for x, y in self.points:

            distance = math.hypot(
                float(x),
                float(y)
            )

            if distance > self.display_range:
                continue

            # Native laser frame:
            # +X upward, +Y leftward
            px = cx - float(y) * scale
            py = cy - float(x) * scale

            screen_points.append(
                QPointF(px, py)
            )

        if screen_points:

            painter.drawPoints(
                QPolygonF(screen_points)
            )

        painter.restore()

        # LiDAR sensor origin
        painter.setPen(Qt.NoPen)

        painter.setBrush(
            QColor("#facc15")
        )

        painter.drawEllipse(
            QPointF(cx, cy),
            3.5,
            3.5
        )

        # Scan statistics
        painter.setPen(
            QColor("#38bdf8")
        )

        painter.setFont(
            QFont("Monospace", 8)
        )

        nearest = (
            f"{self.nearest_distance:.2f}m"
            if self.nearest_distance is not None
            else "--"
        )

        stats = (
            f"{self.scan_rate_hz:.1f} Hz | "
            f"NEAR: {nearest} | "
            f"{self.valid_points}/{self.total_points}"
        )

        painter.drawText(
            QRectF(
                0,
                height - 36,
                width,
                18
            ),
            Qt.AlignCenter,
            stats
        )

        painter.setPen(
            QColor("#94a3b8")
        )

        painter.drawText(
            QRectF(
                0,
                height - 18,
                width,
                16
            ),
            Qt.AlignCenter,
            f"LASER FRAME | VIEW: "
            f"{self.display_range:.2f}m"
        )
