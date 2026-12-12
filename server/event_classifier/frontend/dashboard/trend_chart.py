from PySide6.QtCharts import (
    QChart,
    QChartView,
    QBarSet,
    QStackedBarSeries,
    QValueAxis
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QFont, QCursor
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QGraphicsSimpleTextItem,
    QToolTip
)

from server.processing_layer.enums import EventCategory
from server.db.repository import TelemetryRepository
from server.processing_layer.sql_queries import SELECT_EVENTS_TREND_PREVIOUS_PERIOD

class TelemetryStackedBarChart(QChartView):

    def __init__(
        self,
        data_source_dropdown: QComboBox,
        frequency_dropdown: QComboBox,
        start_date_picker: QDateEdit,
        end_date_picker: QDateEdit,
        repository: TelemetryRepository
    ):
        super().__init__()

        self.data_source_dropdown = data_source_dropdown
        self.frequency_dropdown = frequency_dropdown
        self.start_date_picker = start_date_picker
        self.end_date_picker = end_date_picker
        self.repository = repository

        self.data = []

        self.setRenderHint(QPainter.RenderHint.Antialiasing)

    def add_tooltips(
        self,
        series: QStackedBarSeries,
        periods: list,
        data: list
    ):
        lookup = {
            (
                row["period_start"],
                row["class"] or "Unclassified"
            ): row
            for row in data
        }

        def on_hovered(
            status: bool,
            index: int,
            bar_set: QBarSet
        ):
            if not status:
                QToolTip.hideText()
                return

            period = periods[index]
            class_name = bar_set.label()

            row = lookup.get((period, class_name))

            if row is None:
                QToolTip.hideText()
                return

            hours = row["total_hours"] or 0
            percentage = row["percentage_distribution"] or 0

            tooltip = (
                f"Period: {period}\n"
                f"Category: {class_name}\n"
                f"Duration: {hours:.2f} h\n"
                f"Percentage: {percentage:.2f}%"
            )

            QToolTip.showText(
                QCursor.pos(),
                tooltip
            )

        series.hovered.connect(on_hovered)

    def add_adaptive_labels(
        self,
        chart: QChart,
        series: QStackedBarSeries,
        axis_y: QValueAxis,
        periods: list,
        as_percentage: bool
    ):
        labels = []
        font = QFont("Segoe UI", 9)

        # Create a label for every non-empty stack
        for index in range(len(periods)):
            cumulative_value = 0.0

            for bar_set in series.barSets():
                value = bar_set.at(index)

                if value <= 0:
                    continue

                text = (
                    f"{value:.1f}%"
                    if as_percentage
                    else f"{value:.1f} h"
                )

                label = QGraphicsSimpleTextItem(text, chart)
                label.setFont(font)
                label.setBrush(QColor("#FFFFFF"))
                label.setZValue(100)

                label.setAcceptedMouseButtons(
                    Qt.MouseButton.NoButton
                )
                label.setAcceptHoverEvents(False)
                label.hide()

                labels.append((
                    label,
                    index,
                    cumulative_value,
                    value
                ))

                cumulative_value += value

        def update_labels(*_):
            plot_area = chart.plotArea()
            y_range = axis_y.max() - axis_y.min()

            if plot_area.isEmpty() or y_range <= 0:
                for label, *_ in labels:
                    label.hide()
                return

            category_width = plot_area.width() / len(periods)

            bar_width = (
                category_width * series.barWidth()
            )

            pixels_per_unit = (
                plot_area.height() / y_range
            )

            for label, index, bottom, value in labels:

                segment_height = value * pixels_per_unit

                bounds = label.boundingRect()

                # Only show labels that fit inside the stack
                fits = (
                    segment_height >= bounds.height() + 6
                    and bar_width >= bounds.width() + 8
                )

                label.setVisible(fits)

                if not fits:
                    continue

                center_x = (
                    plot_area.left()
                    + category_width * (index + 0.5)
                )

                center_y = (
                    plot_area.bottom()
                    - (
                        bottom + value / 2 - axis_y.min()
                    ) * pixels_per_unit
                )

                label.setPos(
                    center_x - bounds.center().x(),
                    center_y - bounds.center().y()
                )

        # Recalculate positions when the chart is resized
        chart.plotAreaChanged.connect(update_labels)
        axis_y.rangeChanged.connect(update_labels)

        update_labels()
    def refresh_dashboard(self, is_percentage: bool = False):

        source = self.data_source_dropdown.currentData()
        frequency = self.frequency_dropdown.currentData()
        start_date = self.start_date_picker.date().toPython()
        end_date = self.end_date_picker.date().toPython()

        table_name = 'browser_events' if source=='browser' else 'os_events'
        self.data = self.repository.get_events(
            SELECT_EVENTS_TREND_PREVIOUS_PERIOD.format(table=table_name, frequency=frequency),
            {
                "startDate": start_date,
                "endDate": end_date
            }
        )

        self.populate_chart(
            self.data,
            as_percentage=is_percentage
        )


    def populate_chart(
        self,
        data: list,
        as_percentage: bool = False
    ):
        self.data = data

        chart = QChart()
        chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        chart.setTitle("Activity trend")
        chart.setBackgroundBrush(QColor("#1E1E2E"))
        chart.setTitleBrush(QColor("#CDD6F4"))
        chart.setLocalizeNumbers(False)

        # Handle empty query results
        if not data:
            chart.setTitle("No data available")
            self._replace_chart(chart)
            return

        # Select the SQL metric
        value_column = (
            "percentage_distribution"
            if as_percentage
            else "total_hours"
        )

        # Extract X-axis categories
        periods = sorted({
            row["period_start"]
            for row in data
        })

        # Extract activity classifications
        classes = sorted({
            row["class"] or "Unclassified"
            for row in data
        })

        # Index SQL results by period and class
        values = {
            (
                row["period_start"],
                row["class"] or "Unclassified"
            ): row[value_column] or 0
            for row in data
        }

        # Create stacked bar series
        series = QStackedBarSeries()
        series.setLabelsVisible(False)
        series.setBarWidth(0.7)

        for class_name in classes:

            bar_set = QBarSet(class_name)

            bar_set.append([
                values.get((period, class_name), 0)
                for period in periods
            ])

            bar_set.setColor(
                QColor(
                    EventCategory.get_color(class_name)
                )
            )

            series.append(bar_set)

        chart.addSeries(series)

        # Automatically create axes
        chart.createDefaultAxes()

        axis_x = chart.axes(
            Qt.Orientation.Horizontal
        )[0]

        axis_y = chart.axes(
            Qt.Orientation.Vertical
        )[0]

        # Configure X-axis
        axis_x.setCategories(periods)
        axis_x.setLabelsAngle(-45)
        axis_x.setLabelsColor(QColor("#CDD6F4"))
        axis_x.setGridLineVisible(False)

        # Configure Y-axis
        axis_y.setLabelsColor(QColor("#CDD6F4"))
        axis_y.setGridLineColor(QColor("#383848"))
        axis_y.setTickCount(6)

        if as_percentage:
            axis_y.setRange(0, 100)
            axis_y.setTitleText("Percentage")
            axis_y.setLabelFormat("%.0f%%")

            series.setLabelsFormat("@value%")

        else:
            if axis_y.max() <= 0:
                axis_y.setRange(0, 1)
            else:
                axis_y.setMin(0)
                axis_y.applyNiceNumbers()

            axis_y.setTitleText("Time spent (hours)")
            axis_y.setLabelFormat("%.1f h")

            series.setLabelsFormat("@value h")


        # Legend
        chart.legend().show()
        chart.legend().setLabelColor(QColor("#CDD6F4"))
        chart.legend().setAlignment(
            Qt.AlignmentFlag.AlignBottom
        )

        # Tooltips
        self.add_tooltips(
            series=series,
            periods=periods,
            data=data
        )

        # Replace the existing chart
        QToolTip.hideText()
        self._replace_chart(chart)

        # Adaptive labels
        self.add_adaptive_labels(
            chart=chart,
            series=series,
            axis_y=axis_y,
            periods=periods,
            as_percentage=as_percentage
        )


    def _replace_chart(self, chart: QChart):
        old_chart = self.chart()

        self.setChart(chart)

        if old_chart is not None:
            old_chart.deleteLater()