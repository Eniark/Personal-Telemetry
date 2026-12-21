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
    QLabel,
    QDateEdit,
    QStackedWidget,
    QSizePolicy
)
from PySide6.QtCore import QTimer, QDate, Qt, QSignalBlocker

<<<<<<< HEAD
from telemetry_shared.utils import validate_env_variable
from .configs import (
=======
from server.shared.utils import create_db_connection
from server.db.repository import TelemetryRepository
from server.shared.configs import (
    DB_PATH,
>>>>>>> main
    MEDIA_FOLDER,
    DASHBOARD_REFRESH_INTERVAL_MS
)

from .dashboard.draggable_button import DraggableButton
from telemetry_shared.enums import SlidingStrategy
from .dashboard.telemetry_panel import TelemetryPanel
from .tables.table_widgets import OsEventsTable, BrowserEventsTable
from .dashboard.distribution_chart import TelemetryDistributionChart
from .dashboard.trend_chart import TelemetryStackedBarChart
from .dashboard.button_group import ButtonGroup
from .api_client import TelemetryAPIClient

from dotenv import load_dotenv

load_dotenv()


def create_panel(
    api_client: TelemetryAPIClient,
    screen_size: int
) -> TelemetryPanel:

    panel = TelemetryPanel(screen_size=screen_size)
    layout = QVBoxLayout(panel)

    tabs = QTabWidget()

    # TABLE TAB
    # ==============================================

    table_tab = QWidget()
    table_layout = QVBoxLayout(table_tab)

    button_layout = QHBoxLayout()

    refresh_button = QPushButton("Refresh")
    refresh_button.setFixedSize(100, 25)

    quit_button = QPushButton("Exit")
    quit_button.setFixedSize(100, 25)

    button_layout.addWidget(refresh_button)
    button_layout.addWidget(quit_button)
    button_layout.addStretch()

    browser_events_table = BrowserEventsTable(api_client=api_client)

    os_events_table = OsEventsTable(api_client=api_client)

    os_events_table.os_event_selected.connect(
        browser_events_table.populate_table
    )

    table_layout.addLayout(button_layout)
    table_layout.addWidget(os_events_table)
    table_layout.addWidget(browser_events_table)

    # SHARED DASHBOARD FILTERS
    # ==============================================

    filters_widget = QWidget()
    filter_layout = QHBoxLayout(filters_widget)

    filter_layout.setContentsMargins(0, 0, 0, 0)
    filter_layout.setSpacing(8)

    # Event source dropdown
    event_source = QComboBox()
    event_source.addItem("OS Events", "os_events")
    event_source.addItem("Browser Events", "browser_events")
    event_source.setFixedWidth(160)

    # Time range dropdown
    time_range = QComboBox()
    time_range.addItem("Today", "today")
    time_range.addItem("This week", "current_week")
    time_range.addItem("This month", "current_month")
    time_range.setFixedWidth(160)

    # Date picker factory
    def create_date_picker(date: QDate) -> QDateEdit:
        picker = QDateEdit()
        picker.setCalendarPopup(True)
        picker.setDisplayFormat("dd.MM.yyyy")
        picker.setMaximumDate(QDate.currentDate())
        picker.setDate(date)
        picker.setFixedWidth(130)
        picker.setKeyboardTracking(False)

        return picker

    # Start and end date pickers
    start_date_picker = create_date_picker(
        QDate.currentDate().addDays(-6)
    )

    end_date_picker = create_date_picker(
        QDate.currentDate()
    )

    # Prevent invalid date ranges
    start_date_picker.setMaximumDate(
        end_date_picker.date()
    )

    end_date_picker.setMinimumDate(
        start_date_picker.date()
    )

    start_date_picker.dateChanged.connect(
        end_date_picker.setMinimumDate
    )

    end_date_picker.dateChanged.connect(
        start_date_picker.setMaximumDate
    )

    # DISTRIBUTION FILTERS
    # ==============================================

    distribution_filters = QWidget()
    distribution_filter_layout = QHBoxLayout(
        distribution_filters
    )

    distribution_filter_layout.setContentsMargins(
        0, 0, 0, 0
    )
    distribution_filter_layout.setSpacing(8)

    distribution_filter_layout.addWidget(
        QLabel("Time range:")
    )
    distribution_filter_layout.addWidget(time_range)
    distribution_filter_layout.addStretch()

    # TREND FILTERS
    # ==============================================

    trend_filters = QWidget()
    trend_filter_layout = QHBoxLayout(trend_filters)

    trend_filter_layout.setContentsMargins(0, 0, 0, 0)
    trend_filter_layout.setSpacing(8)

    # Frequency dropdown
    frequency_dropdown = QComboBox()
    frequency_dropdown.addItem("Daily", "daily")
    frequency_dropdown.addItem("Weekly", "weekly")
    frequency_dropdown.addItem("Monthly", "monthly")
    frequency_dropdown.addItem("Quarterly", "quarterly")
    frequency_dropdown.addItem("Yearly", "yearly")
    frequency_dropdown.setFixedWidth(160)

    trend_filter_layout.addWidget(
        QLabel("Frequency:")
    )
    trend_filter_layout.addWidget(frequency_dropdown)

    trend_filter_layout.addWidget(QLabel("Start date:"))
    trend_filter_layout.addWidget(start_date_picker)

    trend_filter_layout.addWidget(QLabel("End date:"))
    trend_filter_layout.addWidget(end_date_picker)

    trend_filter_layout.addStretch()

    # DYNAMIC FILTER STACK
    # ==============================================

    filter_stack = QStackedWidget()

    filter_stack.setSizePolicy(
        QSizePolicy.Policy.Maximum,
        QSizePolicy.Policy.Preferred
    )

    filter_stack.addWidget(distribution_filters)
    filter_stack.addWidget(trend_filters)

    filter_stack.setCurrentWidget(distribution_filters)

    # Absolute / Percentage switch
    display_mode_group = ButtonGroup()

    filter_layout.addWidget(QLabel("Event source:"))
    filter_layout.addWidget(event_source)

    filter_layout.addWidget(
        filter_stack,
        alignment=Qt.AlignmentFlag.AlignLeft
    )

    filter_layout.addStretch()
    filter_layout.addWidget(display_mode_group)

    # DISTRIBUTION TAB
    # ==============================================

    distribution_tab = QWidget()
    distribution_layout = QVBoxLayout(distribution_tab)

    distribution_chart = TelemetryDistributionChart(
        data_source_dropdown=event_source,
        time_range_drpdwn=time_range,
        api_client=api_client,
    )

    distribution_layout.addWidget(distribution_chart)

    # TREND TAB
    # ==============================================

    trend_tab = QWidget()
    trend_layout = QVBoxLayout(trend_tab)

    trend_chart = TelemetryStackedBarChart(
        data_source_dropdown=event_source,
        frequency_dropdown=frequency_dropdown,
        start_date_picker=start_date_picker,
        end_date_picker=end_date_picker,
        api_client=api_client,
    )

    trend_layout.addWidget(trend_chart)

    # REGISTER TABS
    # ==============================================

    tabs.addTab(table_tab, "Events")
    tabs.addTab(distribution_tab, "Distribution")
    tabs.addTab(trend_tab, "Trend")

    layout.addWidget(filters_widget)
    layout.addWidget(tabs)

    # CHART MANAGEMENT
    # ==============================================

    charts = {
        distribution_tab: distribution_chart,
        trend_tab: trend_chart
    }

    dashboard_filters = {
        distribution_tab: distribution_filters,
        trend_tab: trend_filters
    }

    def get_active_chart():
        return charts.get(tabs.currentWidget())

    def refresh_dashboard():
        chart = get_active_chart()

        if chart is None:
            return

        chart.refresh_dashboard(
            is_percentage=display_mode_group.is_percentage()
        )

    def on_display_mode_changed(is_percentage: bool):
        chart = get_active_chart()

        if chart is None:
            return

        chart.populate_chart(
            chart.data,
            as_percentage=is_percentage
        )

    def on_frequency_changed():
        frequency = frequency_dropdown.currentData()
        today = QDate.currentDate()

        match frequency:
            case "daily":
                start_date = today.addDays(-6)

            case "weekly":
                monday = today.addDays(1 - today.dayOfWeek())
                start_date = monday.addDays(-21)

            case "monthly":
                first_day = QDate(today.year(), today.month(), 1)
                start_date = first_day.addMonths(-2)

            case "quarterly":
                quarter_start_month = ((today.month() - 1) // 3) * 3 + 1

                quarter_start = QDate(
                    today.year(),
                    quarter_start_month,
                    1
                )

                start_date = quarter_start.addMonths(-6)

            case "yearly":
                start_date = QDate(today.year() - 1, 1, 1)

            case _:
                return

        with (
            QSignalBlocker(start_date_picker),
            QSignalBlocker(end_date_picker)
        ):
            end_date_picker.setMaximumDate(today)
            end_date_picker.setDate(today)

            start_date_picker.setMaximumDate(today)
            start_date_picker.setDate(start_date)

            end_date_picker.setMinimumDate(start_date)

        refresh_dashboard()

    def on_tab_changed():
        current_tab = tabs.currentWidget()

        active_filters = dashboard_filters.get(current_tab)

        filters_widget.setVisible(
            active_filters is not None
        )

        if active_filters is not None:
            filter_stack.setCurrentWidget(active_filters)

        refresh_dashboard()

    # REFRESH TIMER
    # ==============================================

    refresh_timer = QTimer(panel)
    refresh_timer.setInterval(DASHBOARD_REFRESH_INTERVAL_MS)
    refresh_timer.timeout.connect(refresh_dashboard)
    refresh_timer.start()

    # SIGNAL CONNECTIONS
    # ==============================================

    event_source.currentIndexChanged.connect(
        refresh_dashboard
    )

    time_range.currentIndexChanged.connect(
        refresh_dashboard
    )
    frequency_dropdown.currentIndexChanged.connect(
        on_frequency_changed
    )

    start_date_picker.dateChanged.connect(
        refresh_dashboard
    )

    end_date_picker.dateChanged.connect(
        refresh_dashboard
    )

    display_mode_group.mode_changed.connect(
        on_display_mode_changed
    )

    tabs.currentChanged.connect(on_tab_changed)

    refresh_button.clicked.connect(
        os_events_table.populate_table
    )

    quit_button.clicked.connect(QApplication.quit)

    # INITIALIZATION
    # ==============================================

    on_tab_changed()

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


def position_widgets(
    button: DraggableButton,
    panel: TelemetryPanel
) -> None:

    screen = QApplication.primaryScreen()
    geometry = screen.availableGeometry()

    button_x = geometry.right() - button.width()
    button_y = geometry.center().y() - button.height() // 2

    button.move(button_x, button_y)
    panel.move(geometry.right(), button_y)


def connect_signals(
    button: DraggableButton,
    panel: TelemetryPanel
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
    validated_env_vars = validate_env_variable(REQUIRED_ENV_VARS=["TELEMETRY_SERVER_HOST", "TELEMETRY_SERVER_PORT"])
    TELEMETRY_SERVER_URL = f'{validated_env_vars[0]}:{validated_env_vars[1]}'
    
    api_client = TelemetryAPIClient(base_url=TELEMETRY_SERVER_URL)
    app = QApplication(sys.argv)

    screen_width = (
        QApplication.primaryScreen()
        .availableGeometry()
        .width()
    )

    panel = create_panel(api_client, screen_width)
    button = create_button()

    position_widgets(button, panel)
    connect_signals(button, panel)

    button.show()
    panel.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())