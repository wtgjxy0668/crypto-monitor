"""Lightweight sparkline widget for price cards."""

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from config.settings import get_settings_manager


class Sparkline(QWidget):
    """A minimal line chart without labels."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: list[float] = []
        self.setMinimumHeight(16)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_data(self, data: list[float]):
        """Store data points and repaint."""
        self._data = list(data or [])
        self.update()

    def paintEvent(self, event):
        if len(self._data) < 2:
            return

        width = self.width()
        height = self.height()
        if width <= 1 or height <= 2:
            return

        settings = get_settings_manager().settings
        is_green_up = getattr(settings, "color_schema", "standard") == "standard"
        is_positive = self._data[-1] >= self._data[0]
        color = QColor("#4CAF50" if is_positive == is_green_up else "#F44336")

        min_value = min(self._data)
        max_value = max(self._data)
        value_range = max_value - min_value
        drawable_height = height - 2

        points = []
        for index, value in enumerate(self._data):
            x = index * (width - 1) / (len(self._data) - 1)
            if value_range > 0:
                ratio = (value - min_value) / value_range
            else:
                ratio = 0.5
            y = 1 + (1 - ratio) * drawable_height
            points.append(QPointF(x, y))

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(color)
        pen.setWidthF(1.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        for start, end in zip(points, points[1:]):
            painter.drawLine(start, end)
        painter.end()
