
from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtGui import (
    QPainter,
    QColor,
    QPen,
    QFont,
    QPainterPath
)
from PyQt5.QtWidgets import QWidget


class AttitudeWidget(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.roll = 0.0
        self.pitch = 0.0
        self.yaw = 0.0

        self.status = "WAITING"

        self.setMinimumSize(180, 160)

    def set_attitude(self, roll, pitch, yaw):

        self.roll = roll
        self.pitch = pitch
        self.yaw = yaw

        self.status = "RECEIVING"
        self.update()

    def set_status(self, status):

        self.status = status
        self.update()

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

        # Waiting or stale data
        if self.status != "RECEIVING":

            painter.setPen(QColor("#94a3b8"))
            painter.setFont(QFont("Monospace", 10))

            painter.drawText(
                self.rect(),
                Qt.AlignCenter,
                f"ATTITUDE: {self.status}"
            )

            return

        # Scalable instrument geometry
        cx = width / 2
        cy = (height - 42) / 2

        radius = min(
            width * 0.38,
            (height - 58) * 0.44
        )

        pitch_scale = radius / 35.0

        circle = QRectF(
            cx - radius,
            cy - radius,
            radius * 2,
            radius * 2
        )

        # Circular clipping area
        clip = QPainterPath()
        clip.addEllipse(circle)

        painter.save()
        painter.setClipPath(clip)

        # Moving horizon
        painter.translate(cx, cy)
        painter.rotate(-self.roll)

        painter.translate(
            0,
            self.pitch * pitch_scale
        )

        extent = radius * 10

        # Sky
        painter.fillRect(
            QRectF(
                -extent,
                -extent,
                extent * 2,
                extent
            ),
            QColor("#267bb5")
        )

        # Ground
        painter.fillRect(
            QRectF(
                -extent,
                0,
                extent * 2,
                extent
            ),
            QColor("#89572f")
        )

        # Horizon line
        painter.setPen(
            QPen(QColor("#ffffff"), 2)
        )

        painter.drawLine(
            QPointF(-extent, 0),
            QPointF(extent, 0)
        )

        # Pitch ladder
        painter.setFont(QFont("Monospace", 8))

        for angle in range(-90, 91, 10):

            if angle == 0:
                continue

            y = -angle * pitch_scale

            line_width = (
                radius * 0.32
                if angle % 20 == 0
                else radius * 0.20
            )

            painter.setPen(
                QPen(QColor("#ffffff"), 1)
            )

            painter.drawLine(
                QPointF(-line_width, y),
                QPointF(line_width, y)
            )

            painter.drawText(
                QRectF(
                    -line_width - 35,
                    y - 8,
                    30,
                    16
                ),
                Qt.AlignRight | Qt.AlignVCenter,
                str(abs(angle))
            )

            painter.drawText(
                QRectF(
                    line_width + 5,
                    y - 8,
                    30,
                    16
                ),
                Qt.AlignLeft | Qt.AlignVCenter,
                str(abs(angle))
            )

        painter.restore()

        # Instrument border
        painter.setPen(
            QPen(QColor("#64748b"), 2)
        )

        painter.drawEllipse(circle)

        # Roll scale
        painter.save()
        painter.translate(cx, cy)

        for angle in range(-60, 61, 15):

            painter.save()
            painter.rotate(angle)

            tick = 9 if angle % 30 == 0 else 5

            painter.setPen(
                QPen(QColor("#e2e8f0"), 1.5)
            )

            painter.drawLine(
                QPointF(0, -radius),
                QPointF(0, -radius + tick)
            )

            painter.restore()

        painter.restore()

        # Fixed aircraft reference symbol
        painter.setPen(
            QPen(QColor("#facc15"), 3)
        )

        wing = radius * 0.65
        inner = radius * 0.25

        painter.drawLine(
            QPointF(cx - wing, cy),
            QPointF(cx - inner, cy)
        )

        painter.drawLine(
            QPointF(cx - inner, cy),
            QPointF(cx - inner * 0.5, cy + 8)
        )

        painter.drawLine(
            QPointF(cx + wing, cy),
            QPointF(cx + inner, cy)
        )

        painter.drawLine(
            QPointF(cx + inner, cy),
            QPointF(cx + inner * 0.5, cy + 8)
        )

        painter.setBrush(QColor("#facc15"))

        painter.drawEllipse(
            QPointF(cx, cy),
            2.5,
            2.5
        )

        # Digital attitude values
        painter.setPen(QColor("#38bdf8"))
        painter.setFont(QFont("Monospace", 9))

        values = (
            f"ROLL {self.roll:+.1f}°   "
            f"PITCH {self.pitch:+.1f}°   "
            f"YAW {self.yaw:+.1f}°"
        )

        painter.drawText(
            QRectF(
                0,
                height - 36,
                width,
                30
            ),
            Qt.AlignCenter,
            values
        )
