import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QPushButton,
    QVBoxLayout,
    QTabWidget,
    QWidget,
    QComboBox,
    QLabel
)

from PySide6.QtCharts import QStackedBarSeries

from PySide6.QtCore import QTimer
from shared.utils import create_db_connection
from server.db.repository import TelemetryRepository
from shared.configs import DB_PATH, MEDIA_FOLDER, DASHBOARD_REFRESH_INTERVAL_MS

from .draggable_button import DraggableButton
from .enums import SlidingStrategy
from .telemetry_panel import TelemetryPanel
from .tables.table_widgets import OsEventsTable, BrowserEventsTable
from .dashboard.bar_chart import TelemetryBarChart
from .dashboard.button_group import ButtonGroup

def create_repository() -> TelemetryRepository:
    db = create_db_connection(DB_PATH, mode='row_factory')
    return TelemetryRepository(db)


def create_panel(repository: TelemetryRepository, screen_size: int) -> TelemetryPanel:

    panel = TelemetryPanel(screen_size=screen_size)
    layout = QVBoxLayout(panel)

    tabs = QTabWidget()

    # TABLE TAB
    # ==============================================
    table_tab = QWidget()
    table_layout = QVBoxLayout(table_tab)

    button_layout = QHBoxLayout()

    refresh_button = QPushButton('Refresh')
    refresh_button.setFixedSize(100, 25)

    quit_button = QPushButton('Exit')
    quit_button.setFixedSize(100, 25)

    button_layout.addWidget(refresh_button)
    button_layout.addWidget(quit_button)
    button_layout.addStretch()

    browser_events_table = BrowserEventsTable(repository=repository)

    os_events_table = OsEventsTable(repository=repository)

    os_events_table.os_event_selected.connect(
        browser_events_table.populate_table
    )

    table_layout.addLayout(button_layout)
    table_layout.addWidget(os_events_table)
    table_layout.addWidget(browser_events_table)
    # ==============================================

    # DISTRIBUTION TAB
    # ==============================================
    dashboard_tab = QWidget()
    dashboard_layout = QVBoxLayout(dashboard_tab)

    filter_layout = QHBoxLayout()

    # Event source dropdown
    event_source = QComboBox()
    event_source.addItem("OS Events", "os")
    event_source.addItem("Browser Events", "browser")
    event_source.setFixedWidth(160)

    # Time range dropdown
    time_range = QComboBox()
    time_range.addItem("Last 24 hours", 1)
    time_range.addItem("Last 7 days", 7)
    time_range.addItem("Last 30 days", 30)
    time_range.setFixedWidth(160)




    filter_layout.addWidget(QLabel("Event source:"))
    filter_layout.addWidget(event_source)

    filter_layout.addWidget(QLabel("Time range:"))
    filter_layout.addWidget(time_range)

    filter_layout.addStretch()

    # Chart
    telemetry_chart = TelemetryBarChart(
        event_source_drpdwn=event_source,
        time_range_drpdwn=time_range,
        repository=repository
    )

    dashboard_layout.addLayout(filter_layout)
    dashboard_layout.addWidget(telemetry_chart)

    # ==============================================

    # TREND TAB
    # ==============================================
    trend_tab = QWidget()
    trend_layout = QVBoxLayout(trend_tab)

    # Absolute vs Percentage buttons
    display_mode_group = ButtonGroup(telemetry_bar_chart=telemetry_chart)
    filter_layout.addWidget(display_mode_group)

    def refresh_dashboard():
        telemetry_chart.refresh_dashboard(
            is_percentage=display_mode_group.is_percentage()
        )

    # ==============================================


    tabs.addTab(table_tab, "Events")
    tabs.addTab(dashboard_tab, "Distribution")
    tabs.addTab(trend_tab, "Trend")

    layout.addWidget(tabs)

    # Refresh settings
    refresh_timer = QTimer(panel)
    refresh_timer.setInterval(DASHBOARD_REFRESH_INTERVAL_MS)
    refresh_timer.timeout.connect(refresh_dashboard)
    refresh_timer.start()

    # Dropdowns
    event_source.currentIndexChanged.connect(refresh_dashboard)
    time_range.currentIndexChanged.connect(refresh_dashboard)
    refresh_dashboard()
    # Table refresh
    refresh_button.clicked.connect(os_events_table.populate_table)
    quit_button.clicked.connect(QApplication.quit)

    return panel


def create_button() -> DraggableButton:

    BTN_WIDTH = 50
    BTN_HEIGHT = 36
    icon_path = MEDIA_FOLDER / "right-arrow.png"

    button = DraggableButton(
        width=BTN_WIDTH,
        height=BTN_HEIGHT,
        icon=QIcon(str(icon_path)),
    )

    return button


def position_widgets(button: DraggableButton, panel: TelemetryPanel) -> None:
    screen = QApplication.primaryScreen()
    geometry = screen.availableGeometry()

    button_x = geometry.right() - button.width()
    button_y = geometry.center().y() - button.height() // 2

    button.move(button_x, button_y)
    panel.move(geometry.right(), button_y)


def connect_signals(
    button: DraggableButton,
    panel: TelemetryPanel,
) -> None:

    button.dragged.connect(panel.on_button_dragged)

    def on_button_clicked() -> None:
        if button.is_dragged:
            return

        strategy = (
            SlidingStrategy.OUT
            if button.is_slided_in
            else SlidingStrategy.IN
        )

        button.slide(
            panel=panel,
            strategy=strategy,
        )

    button.clicked.connect(on_button_clicked)


def main() -> int:
    app = QApplication(sys.argv)

    repository = create_repository()

    screen_width = QApplication.primaryScreen().availableGeometry().width()
    panel = create_panel(repository, screen_width)
    button = create_button()

    position_widgets(button, panel)
    connect_signals(button, panel)

    button.show()
    panel.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())