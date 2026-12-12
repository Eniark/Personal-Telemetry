from PySide6.QtCharts import (
    QChart,
    QChartView,
    QBarSet,
    QBarSeries,
    QBarCategoryAxis,
    QValueAxis,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor
from server.db.repository import TelemetryRepository
from server.processing_layer.sql_queries import SELECT_EVENTS_DISTRIBUTION_PREVIOUS_PERIOD

class TelemetryDistributionChart(QChartView):

    def __init__(self, data_source_dropdown, time_range_drpdwn, repository: TelemetryRepository, parent=None):
        super().__init__(parent)
        self.data_source_dropdown = data_source_dropdown
        self.time_range_drpdwn = time_range_drpdwn
        self.repository = repository


        

        self.setRenderHint(QPainter.RenderHint.Antialiasing)

    def populate_chart(
        self,
        data: list,
        as_percentage: bool = False
    ):
        chart = QChart()
        chart.setTheme(QChart.ChartTheme.ChartThemeDark)
        chart.setTitle("Activity distribution")
        chart.setBackgroundBrush(QColor("#1E1E2E"))
        chart.setTitleBrush(QColor("#CDD6F4"))
        chart.setLocalizeNumbers(False)

        # Select data column
        value_column = (
            "percentage_distribution" if as_percentage else "total_hours"
        )

        categories = [
            row["class"] or "Unclassified"
            for row in data
        ]

        values = [
            row[value_column] or 0
            for row in data
        ]

        # Configure bars
        bar_set = QBarSet(
            "Percentage" if as_percentage else "Hours"
        )

        bar_set.append(values)
        bar_set.setColor(QColor("#818CF8"))
        bar_set.setLabelColor(QColor("#CDD6F4"))

        # Configure series
        series = QBarSeries()
        series.append(bar_set)
        series.setLabelsVisible(True)
        series.setLabelsPrecision(4)
        series.setBarWidth(0.6)

        chart.addSeries(series)

        # Automatically generate axes
        chart.createDefaultAxes()

        axis_x = chart.axes(Qt.Orientation.Horizontal)[0]
        axis_y = chart.axes(Qt.Orientation.Vertical)[0]

        # Configure X-axis
        axis_x.clear()
        axis_x.append(categories)
        axis_x.setLabelsColor(QColor("#CDD6F4"))
        axis_x.setGridLineVisible(False)

        # Configure Y-axis
        axis_y.setLabelsColor(QColor("#CDD6F4"))
        axis_y.setGridLineColor(QColor("#383848"))
        axis_y.setTickCount(6)

        if as_percentage:
            axis_y.setTitleText("Percentage")
            axis_y.setRange(0, 100)
            axis_y.setLabelFormat("%.0f%%")

            series.setLabelsFormat("@value%")

        else:
            axis_y.setTitleText("Time spent (hours)")
            axis_y.setMin(0)
            axis_y.applyNiceNumbers()
            axis_y.setLabelFormat("%.1f h")

            series.setLabelsFormat("@value h")

        # Hide legend
        chart.legend().hide()

        # Replace existing chart
        old_chart = self.chart()
        self.setChart(chart)

        if old_chart is not None:
            old_chart.deleteLater()

    def refresh_dashboard(self, is_percentage: bool):
        source = self.data_source_dropdown.currentData()
        days = self.time_range_drpdwn.currentData()

        table_name = 'browser_events' if source=='browser' else 'os_events'
        period = 'month' if days == 30 else 'today'
        
        self.data = self.repository.get_events(
            SELECT_EVENTS_DISTRIBUTION_PREVIOUS_PERIOD.format(table=table_name, period=period)
        )
        self.populate_chart(self.data, is_percentage)


