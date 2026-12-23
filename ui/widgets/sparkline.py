"""Lightweight sparkline widget for price cards."""

import math

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal

from core.i18n import _
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from config.settings import get_settings_manager

_GREEN = "#4CAF50"
_RED = "#F44336"
_MAX_CANDLES = 48


class Sparkline(QWidget):
    clicked = pyqtSignal()
    """A minimal chart: candlesticks or a line without labels."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: list[float] = []
        self._candles: list[tuple[float, float, float, float]] = []; self._drawn_candle_count = 0
        self.setMinimumHeight(20)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(_("Click to switch K-line period"))
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_data(self, data: list[float]):
        """Store data points and repaint."""
        self._candles = []
        self._data = list(data or [])
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def set_background_color(self, color):
        self._bg_color=color; self.update()
    def set_background_color(self, color):
        self._bg_color=color; self.update()
    def set_candles(self, candles):
        """Store OHLC candles and repaint. Invalid entries are skipped."""
        parsed: list[tuple[float, float, float, float]] = []
        for candle in candles or []:
            try:
                if isinstance(candle, dict):
                    open_ = float(candle["open"])
                    high = float(candle["high"])
                    low = float(candle["low"])
                    close = float(candle["close"])
                else:
                    open_, high, low, close = (float(v) for v in candle[:4])
            except (TypeError, ValueError, KeyError, IndexError):
                continue
            if not all(math.isfinite(v) for v in (open_, high, low, close)):
                continue
            high = max(open_, high, low, close)
            low = min(open_, high, low, close)
            parsed.append((open_, high, low, close))
        self._candles = parsed
        self._data = [c[3] for c in parsed]
        self.update()

    def _visible_candles(self, width):
        """Aggregate candles so each one stays readable at this width."""
        candles = self._candles
        max_candles = max(12, min(_MAX_CANDLES, int(width) // 2))
        if len(candles) <= max_candles:
            return candles
        chunk = math.ceil(len(candles) / max_candles)
        merged = []
        for i in range(0, len(candles), chunk):
            group = candles[i : i + chunk]
            merged.append((group[0][0], max(c[1] for c in group), min(c[2] for c in group), group[-1][3]))
        return merged

    def _paint_candles(self, width, height):
        candles = list(self._candles); self._drawn_candle_count = len(candles)
        if not candles:
            return
        settings = get_settings_manager().settings
        is_green_up = getattr(settings, "color_schema", "standard") == "standard"
        up_color = QColor(_GREEN if is_green_up else _RED)
        down_color = QColor(_RED if is_green_up else _GREEN)
        min_value = min(c[2] for c in candles)
        max_value = max(c[1] for c in candles)
        value_range = max_value - min_value
        drawable_height = max(1.0, height - 2)

        def y_of(value):
            if value_range <= 0:
                return height / 2
            return 1 + (max_value - value) / value_range * drawable_height

        slot = width / len(candles)
        body_width = 1.0
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(QColor(getattr(self,"_bg_color","#454545"))); painter.drawRoundedRect(self.rect(), 4, 4)
        for i, (open_, high, low, close) in enumerate(candles):
            color = up_color if close >= open_ else down_color
            center_x = int(slot * i + slot / 2) + 0.5
            painter.setPen(QPen(color, 1))
            painter.drawLine(QPointF(center_x, y_of(high)), QPointF(center_x, y_of(low)))
            body_top = y_of(max(open_, close))
            body_bottom = y_of(min(open_, close))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRect(QRectF(center_x - body_width / 2, body_top, body_width, max(1.0, body_bottom - body_top)))
        painter.end()

    def paintEvent(self, event):
        if self._candles:
            if self.width() > 1 and self.height() > 2:
                self._paint_candles(self.width(), self.height())
            return
        if len(self._data) < 2:
            return

        width = self.width()
        height = self.height()
        if width <= 1 or height <= 2:
            return

        settings = get_settings_manager().settings
        is_green_up = getattr(settings, "color_schema", "standard") == "standard"
        is_positive = self._data[-1] >= self._data[0]
        color = QColor(_GREEN if is_positive == is_green_up else _RED)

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
