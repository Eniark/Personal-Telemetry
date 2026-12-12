
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QButtonGroup,
    QWidget
)
from .distribution_chart import TelemetryDistributionChart

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QPushButton,
    QButtonGroup
)


class ButtonGroup(QWidget):

    mode_changed = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.absolute_button = QPushButton("#")
        self.percentage_button = QPushButton("%")

        self.absolute_button.setCheckable(True)
        self.percentage_button.setCheckable(True)

        self.display_mode_group = QButtonGroup(self)
        self.display_mode_group.setExclusive(True)

        self.display_mode_group.addButton(
            self.absolute_button, 0
        )
        self.display_mode_group.addButton(
            self.percentage_button, 1
        )

        self.absolute_button.setChecked(True)

        for button in (
            self.absolute_button,
            self.percentage_button
        ):
            button.setFixedSize(40, 28)
            layout.addWidget(button)

            # Keep your existing stylesheet here

        self.percentage_button.toggled.connect(
            self.mode_changed.emit
        )

    def is_percentage(self) -> bool:
        return self.percentage_button.isChecked()

    def on_display_mode_changed(
        self, button_id: int, checked: bool
    ):
        if not checked:
            return

        self.telemetry_bar_chart.populate_chart(
            self.telemetry_bar_chart.data,
            as_percentage=(button_id == 1)
        )
