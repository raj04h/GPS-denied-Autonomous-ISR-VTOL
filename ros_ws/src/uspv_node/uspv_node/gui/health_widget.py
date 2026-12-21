
import math

from PyQt5.QtCore import Qt

from PyQt5.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QGridLayout,
    QFrame
)


class HealthWidget(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.rows = {}

        self.status_colors = {
            "HEALTHY": "#4ade80",
            "RECEIVING": "#4ade80",
            "DEGRADED": "#f59e0b",
            "STALE": "#ef4444",
            "NO_DATA": "#ef4444",
            "WAITING": "#94a3b8",
            "UNKNOWN": "#94a3b8",
            "ERROR": "#ef4444"
        }

        self.init_ui()

    def init_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(5)

        # Overall Sensor Management status
        self.overall_label = QLabel(
            "SENSOR MANAGEMENT: WAITING"
        )

        self.overall_label.setAlignment(
            Qt.AlignCenter
        )

        layout.addWidget(self.overall_label)

        # Sensor health table
        grid = QGridLayout()

        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(4)

        headers = [
            "STREAM",
            "RATE",
            "AGE",
            "STATUS"
        ]

        for column, text in enumerate(headers):

            label = QLabel(text)

            label.setStyleSheet(
                "color: #64748b;"
                "font-weight: bold;"
                "font-size: 11px;"
            )

            grid.addWidget(label, 0, column)

        sensors = [
            ("rgb", "RGB"),
            ("depth", "DEPTH"),
            ("imu", "RAW IMU"),
            ("attitude", "ATTITUDE"),
            ("lidar", "LIDAR")
        ]

        for row, (key, name) in enumerate(
            sensors, start=1
        ):

            name_label = QLabel(name)
            rate_label = QLabel("--")
            age_label = QLabel("--")
            status_label = QLabel("WAITING")

            name_label.setStyleSheet(
                "color: #e2e8f0;"
            )

            rate_label.setStyleSheet(
                "color: #38bdf8;"
            )

            age_label.setStyleSheet(
                "color: #94a3b8;"
            )

            grid.addWidget(name_label, row, 0)
            grid.addWidget(rate_label, row, 1)
            grid.addWidget(age_label, row, 2)
            grid.addWidget(status_label, row, 3)

            self.rows[key] = {
                "rate": rate_label,
                "age": age_label,
                "status": status_label
            }

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 1)
        grid.setColumnStretch(3, 1)

        layout.addLayout(grid)

        # Divider
        divider = QFrame()

        divider.setFrameShape(QFrame.HLine)

        divider.setStyleSheet(
            "color: #334155;"
        )

        layout.addWidget(divider)

        # Data integrity statistics
        self.integrity_label = QLabel(
            "REGRESSIONS: -- | "
            "EST. MISSING: --"
        )

        self.integrity_label.setAlignment(
            Qt.AlignCenter
        )

        self.integrity_label.setWordWrap(True)

        layout.addWidget(self.integrity_label)

        # Health source information
        self.source_label = QLabel(
            "HEALTH SOURCE: WAITING"
        )

        self.source_label.setAlignment(
            Qt.AlignCenter
        )

        self.source_label.setStyleSheet(
            "color: #64748b;"
            "font-size: 10px;"
        )

        layout.addWidget(self.source_label)

        layout.addStretch()

        self.set_overall_status("WAITING")

    def set_overall_status(self, status):

        color = self.status_colors.get(
            status,
            "#94a3b8"
        )

        self.overall_label.setText(
            f"SENSOR MANAGEMENT: {status}"
        )

        self.overall_label.setStyleSheet(
            f"color: {color};"
            "font-weight: bold;"
            "font-size: 13px;"
        )

    def valid_number(self, value):

        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value >= 0
        )

    def format_rate(self, observed, expected):

        if not self.valid_number(observed):
            return "--"

        if self.valid_number(expected):

            return (
                f"{observed:.1f} / "
                f"{expected:.0f} Hz"
            )

        return f"{observed:.1f} Hz"

    def format_age(self, age):

        if not self.valid_number(age):
            return "--"

        return f"{age * 1000:.0f} ms"

    def update_stream(
        self,
        name,
        status,
        observed_rate=None,
        expected_rate=None,
        age=None
    ):

        if name not in self.rows:
            return

        if not isinstance(status, str):
            status = "UNKNOWN"

        row = self.rows[name]

        row["rate"].setText(
            self.format_rate(
                observed_rate,
                expected_rate
            )
        )

        row["age"].setText(
            self.format_age(age)
        )

        row["status"].setText(status)

        color = self.status_colors.get(
            status,
            "#94a3b8"
        )

        row["status"].setStyleSheet(
            f"color: {color};"
            "font-weight: bold;"
        )

    def update_health(
        self,
        overall_status,
        streams
    ):

        self.set_overall_status(
            overall_status
        )

        if overall_status in (
            "WAITING",
            "STALE"
        ):

            for name in (
                "rgb",
                "depth",
                "imu"
            ):

                self.update_stream(
                    name,
                    overall_status
                )

            self.integrity_label.setText(
                "REGRESSIONS: -- | "
                "EST. MISSING: --"
            )

            self.integrity_label.setStyleSheet(
                "color: #94a3b8;"
            )

            self.source_label.setText(
                f"HEALTH SOURCE: {overall_status}"
            )

            return

        regressions = 0
        missing = 0
        counters_valid = True

        # Sensor Management streams
        for name in ("rgb", "depth", "imu"):

            stream = streams.get(name, {})

            self.update_stream(
                name=name,
                status=stream.get(
                    "status",
                    "UNKNOWN"
                ),
                observed_rate=stream.get(
                    "observed_rate_hz"
                ),
                expected_rate=stream.get(
                    "expected_rate_hz"
                ),
                age=stream.get(
                    "last_message_age_s"
                )
            )

            reg = stream.get(
                "source_timestamp_regressions"
            )

            lost = stream.get(
                "estimated_missing_messages"
            )

            if (
                self.valid_number(reg)
                and self.valid_number(lost)
            ):

                regressions += int(reg)
                missing += int(lost)

            else:

                counters_valid = False

        # Aggregate integrity counters
        if counters_valid:

            self.integrity_label.setText(
                f"REGRESSIONS: {regressions} | "
                f"EST. MISSING: {missing}"
            )

            color = (
                "#4ade80"
                if regressions == 0 and missing == 0
                else "#f59e0b"
            )

        else:

            self.integrity_label.setText(
                "REGRESSIONS: -- | "
                "EST. MISSING: --"
            )

            color = "#94a3b8"

        self.integrity_label.setStyleSheet(
            f"color: {color};"
        )

        self.source_label.setText(
            "SOURCE: SENSOR MANAGEMENT + "
            "LOCAL USPV RECEPTION"
        )

    def update_attitude(
        self,
        status,
        rate=None,
        age=None
    ):

        self.update_stream(
            name="attitude",
            status=status,
            observed_rate=rate,
            expected_rate=20.0,
            age=age
        )

    def update_lidar(
        self,
        status,
        rate=None,
        age=None
    ):

        self.update_stream(
            name="lidar",
            status=status,
            observed_rate=rate,
            expected_rate=10.0,
            age=age
        )
