import logging
import os

from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QContextMenuEvent, QDesktopServices, QMouseEvent
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PyQt6.QtSvgWidgets import QSvgWidget
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import CardWidget, TransparentToolButton
from qfluentwidgets import FluentIcon as FIF

from config.settings import next_card_kline_period, normalize_card_kline_period
from core.i18n import _
from ui.widgets.hover_card import HoverCard
from ui.widgets.sparkline import Sparkline

logger = logging.getLogger(__name__)


def clamp_hover_position(x, y, width, height, available):
    # available is a QRect-like object from screen.availableGeometry(),
    # which already excludes the taskbar. Right/bottom overflow moves
    # the card left/up; left/top overflow moves it right/down. If the
    # card is larger than the available area, pin it to left/top.
    x = max(available.left(), min(x, available.right() - width))
    y = max(available.top(), min(y, available.bottom() - height))
    return x, y


class CryptoCard(CardWidget):
    alert_cleared = pyqtSignal(str)
    ticker_updated = pyqtSignal(str, object)
    card_kline_period_changed = pyqtSignal(str)
    double_clicked = pyqtSignal(str)
    remove_clicked = pyqtSignal(str)
    add_alert_requested = pyqtSignal(str)
    view_alerts_requested = pyqtSignal(str)
    browser_opened_requested = pyqtSignal(str)

    def __init__(self, pair: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("cryptoCard"); self.setMouseTracking(True)
        self.pair = pair
        self._alert_name_red = False
        self._alert_hover_armed=True; self._alert_cursor_pos=None
        self._edit_mode = False
        self._current_percentage = "0.00%"
        self._loaded_icon_url = None
        self._icon_source_index = 0
        self._icon_sources_to_try = []

        self._hover_data = {"high": "0", "low": "0", "quote_volume": "0"}

        self._chart_cache = {}
        self._card_chart_cache = {}
        self._price_color = None
        self._last_price_text = None
        self._last_price_color = None

        self._setup_ui()
        self.hover_card = HoverCard(parent=None)

        self.hover_card.update_theme(self._theme_mode)

        self._card_chart_timer = QTimer(self)
        self._card_chart_timer.timeout.connect(self._fetch_card_chart)
        self._card_chart_timer.start(60000)
        QTimer.singleShot(500, self._fetch_card_chart)


    @staticmethod
    def _short_symbol(text):
        return text[:3] + "." if len(text) > 4 else text

    def update_state(self, state):
        self.update_price(state.current_price, state.trend, state.color)
        self.update_percentage(state.percentage)

        self._hover_data["high"] = state.high_24h
        self._hover_data["low"] = state.low_24h
        self._hover_data["quote_volume"] = state.quote_volume_24h
        self._hover_data["amplitude"] = state.amplitude_24h
        self._hover_data["change"] = state.percentage; self._hover_data["name"] = state.display_name or self.pair.split("-")[0]

        from core.utils import get_display_name

        display_text = get_display_name(self.pair, state.display_name, short=True)
        self.symbol_label.setText(self._short_symbol(display_text))

        if self.hover_card.isVisible():
            self._update_hover_card()

    def set_display_mode(self, mode: str) -> None:
        # Normal: name + sparkline row, price below. Minimal: name and
        # price (with arrow) on one row, no sparkline, no hover card.
        # Safe to call repeatedly; price label is moved, not duplicated.
        mode = "minimal" if mode == "minimal" else "normal"
        self._display_mode = mode
        if mode == "minimal":
            self.sparkline.hide()
            hover_card = getattr(self, "hover_card", None)
            if hover_card is not None:
                hover_card.hide()
            # Tighten name to just fit 4 chars so name + longest price
            # (100000.00 plus arrow) fits one row at 150px / 16px font.
            self.symbol_label.setFixedWidth(32)
            if self._header_layout.indexOf(self.price_label) < 0:
                self._main_layout.removeWidget(self.price_label)
                self._header_layout.insertWidget(2, self.price_label, 1)
            self.price_label.setAlignment(
                Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            )
        else:
            self.symbol_label.setFixedWidth(40)
            self.symbol_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self.sparkline.show()
            if self._main_layout.indexOf(self.price_label) < 0:
                self._header_layout.removeWidget(self.price_label)
                self._main_layout.insertWidget(1, self.price_label)
            self.price_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.updateGeometry()

    def mark_alert_name_red(self):
        self._alert_name_red=True
        self._alert_hover_armed=not self.underMouse()
        from PyQt6.QtGui import QCursor
        self._alert_cursor_pos=QCursor.pos()
        self.setStyleSheet("QWidget#cryptoCard { background-color: #000000; border-radius: 8px; } QWidget#cryptoCard QWidget { background: transparent; } QWidget#cryptoCard QLabel { background: transparent; }"); self.sparkline.set_background_color("#000000")
        self.symbol_label.setStyleSheet("color: #FF0000; background-color: transparent; font-size: 12px; font-weight: bold; padding: 0;")
        self.update()

    def clear_alert_name_red(self):
        self.sparkline.set_background_color("#454545")
        was=self._alert_name_red; self._alert_name_red=False
        self.setStyleSheet("")
        self.symbol_label.setStyleSheet(f"color: #FFFFFF; background-color: transparent; font-size: 12px; font-weight: bold; padding: 0;")
        self.update()
        if was: self.alert_cleared.emit(self.pair)

    def mouseMoveEvent(self, event):
        self._maybe_clear_alert_on_move(event)
        super().mouseMoveEvent(event)

    def _maybe_clear_alert_on_move(self, event):
        if self._alert_name_red and not self._alert_hover_armed and self._alert_cursor_pos is not None:
            from PyQt6.QtGui import QCursor
            if (QCursor.pos()-self._alert_cursor_pos).manhattanLength()>8: self.clear_alert_name_red()

    def enterEvent(self, event):
        if self._alert_name_red and self._alert_hover_armed: self.clear_alert_name_red()
        if getattr(self, "_display_mode", "normal") == "minimal":
            hover_card = getattr(self, "hover_card", None)
            if hover_card is not None:
                hover_card.hide()
            return
        from config.settings import get_settings_manager

        settings = get_settings_manager().settings

        if not settings.hover_enabled:
            super().enterEvent(event)
            return

        self.hover_card.set_visibility(
            settings.hover_show_stats, settings.hover_show_chart
        )
        self._update_hover_card()

        global_pos = self.mapToGlobal(self.rect().topRight())

        # adjustSize first so real width/height are known for clamping
        self.hover_card.adjustSize()
        x_right = global_pos.x() + 5
        x = x_right
        y = global_pos.y()

        screen = self.screen()
        if screen:
            screen_geom = screen.availableGeometry()
            if x + self.hover_card.width() > screen_geom.right():
                x = (
                    self.mapToGlobal(self.rect().topLeft()).x()
                    - self.hover_card.width()
                    - 5
                )

        # Left side overflow flips back to the right side.
        if screen and x < screen_geom.left():
            x = x_right
        # Final clamp on all four sides within the available area
        # (availableGeometry already excludes the taskbar), so the
        # hover card is never cut off at any screen edge.
        if screen:
            x, y = clamp_hover_position(
                x, y, self.hover_card.width(), self.hover_card.height(), screen_geom
            )
        self.hover_card.move(x, y)
        self.hover_card.show()

        self._fetch_history_data()

        super().enterEvent(event)

    def leaveEvent(self, event):
        self._alert_hover_armed=True
        self.hover_card.hide()
        super().leaveEvent(event)

    def _update_hover_card(self):
        parts = self.pair.split("-")
        quote_currency = parts[1] if len(parts) > 1 else ""

        if self.pair.startswith("chain:"):
            quote_currency = "USD"

        self.hover_card.update_data(
            high=self._hover_data["high"],
            low=self._hover_data["low"],
            volume=self._hover_data["quote_volume"],
            quote_currency=quote_currency,
            amplitude=self._hover_data.get("amplitude", "0.00%"),
            change=self._hover_data.get("change", "0.00%"), name=self._hover_data.get("name", ""),
        )

    def _setup_ui(self):
        self.setBorderRadius(8)
        self.setMinimumWidth(100)

        from config.settings import get_settings_manager

        theme_mode = get_settings_manager().settings.theme_mode
        self._theme_mode = theme_mode

        if theme_mode == "dark":
            text_color = "#FFFFFF"
            secondary_color = "#AAAAAA"
        else:
            text_color = "#FFFFFF"
            secondary_color = "#666666"

        layout = QVBoxLayout(self)
        self._main_layout = layout
        self._display_mode = "normal"
        layout.setContentsMargins(4, 3, 4, 3)
        layout.setSpacing(2)

        header_layout = QHBoxLayout()
        self._header_layout = header_layout
        header_layout.setSpacing(4)

        from core.utils import get_display_name

        symbol = self._short_symbol(get_display_name(self.pair, short=True))

        self.symbol_label = QLabel(symbol)
        self.symbol_label.setStyleSheet(
            f"font-weight: bold; font-size: 12px; color: {text_color}; background: transparent;"
        )
        self.symbol_label.setFixedWidth(40); header_layout.addWidget(self.symbol_label)
        if getattr(self, '_alert_name_red', False): self.mark_alert_name_red()
        if getattr(self, '_alert_name_red', False): self.mark_alert_name_red()

        self.sparkline = Sparkline(self)
        self.sparkline.clicked.connect(self._on_sparkline_clicked)
        header_layout.addWidget(self.sparkline, 1)

        self.remove_btn = TransparentToolButton(FIF.DELETE, self)
        self.remove_btn.setFixedSize(20, 20)
        self.remove_btn.setVisible(False)
        self.remove_btn.clicked.connect(lambda: self.remove_clicked.emit(self.pair))
        header_layout.addWidget(self.remove_btn)

        layout.addLayout(header_layout)

        self.price_label = QLabel(_("Loading..."))
        self.price_label.setStyleSheet(
            f"font-size: {self._price_font_size()}px; font-weight: 600; background: transparent;"
        )
        self.price_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.price_label)

    def _get_cache_path(self, ext: str = ".svg") -> str:
        from config.settings import get_settings_manager

        settings_manager = get_settings_manager()
        cache_dir = settings_manager.config_dir / "icon_cache"
        cache_dir.mkdir(exist_ok=True)

        if self.pair.startswith("chain:"):
            parts = self.pair.split(":")
            filename = parts[2] if len(parts) >= 3 else "unknown"
            return str(cache_dir / f"{filename}{ext}")

        symbol = self.pair.split("-")[0].lower()
        return str(cache_dir / f"{symbol}{ext}")

    def _load_from_cache(self) -> bool:
        # Try loading from cache with different extensions
        for ext in [".svg", ".png", ".jpg", ".jpeg"]:
            cache_path = self._get_cache_path(ext)
            if os.path.exists(cache_path):
                try:
                    if ext == ".svg":
                        self.icon_widget.load(cache_path)
                        renderer = self.icon_widget.renderer()
                        if renderer and renderer.isValid():
                            self.icon_widget.show()
                            self.image_label.hide()
                            return True
                    else:
                        from PyQt6.QtGui import QPixmap

                        pixmap = QPixmap(cache_path)
                        if not pixmap.isNull():
                            self.image_label.setPixmap(pixmap)
                            self.image_label.show()
                            self.icon_widget.hide()
                            return True
                except Exception:
                    continue
        return False

    def _load_icon(self, url_override: str = None):
        if self.pair.startswith("chain:") and not url_override:
            if self._load_from_cache():
                return
            return

        if not url_override:
            if self._load_from_cache():
                return

        if url_override:
            self._icon_sources_to_try = [(url_override, "custom", "unknown")]
            self._icon_source_index = 0
        elif not self._icon_sources_to_try:
            from core.icon_sources import IconSourceManager

            symbol = self.pair.split("-")[0]
            sources_with_params = IconSourceManager.get_sources_for_symbol(symbol)

            self._icon_sources_to_try = [
                (
                    IconSourceManager.build_icon_url(source, params),
                    source.name,
                    source.format,
                )
                for source, params in sources_with_params
            ]
            self._icon_source_index = 0

        if self._icon_source_index >= len(self._icon_sources_to_try):
            self.icon_widget.hide()
            self.image_label.hide()
            logger.warning(f"All icon sources exhausted for {self.pair}")
            return

        url, source_name, expected_format = self._icon_sources_to_try[
            self._icon_source_index
        ]
        self._loaded_icon_url = url

        self._network_manager = QNetworkAccessManager(self)

        from config.settings import get_settings_manager

        settings = get_settings_manager().settings
        if settings.proxy.enabled:
            from PyQt6.QtNetwork import QNetworkProxy

            proxy = QNetworkProxy()
            if settings.proxy.type.lower() == "http":
                proxy.setType(QNetworkProxy.ProxyType.HttpProxy)
            else:
                proxy.setType(QNetworkProxy.ProxyType.Socks5Proxy)
            proxy.setHostName(settings.proxy.host)
            proxy.setPort(settings.proxy.port)
            if settings.proxy.username:
                proxy.setUser(settings.proxy.username)
            if settings.proxy.password:
                proxy.setPassword(settings.proxy.password)
            self._network_manager.setProxy(proxy)

        self._network_manager.finished.connect(self._on_icon_loaded)
        request = QNetworkRequest(QUrl(url))
        request.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, "Mozilla/5.0")
        self._network_manager.get(request)
        logger.debug(f"Fetching icon for {self.pair} from {source_name}: {url}")

    def _on_icon_loaded(self, reply: QNetworkReply):
        if reply.error() == QNetworkReply.NetworkError.NoError:
            data = reply.readAll()
            if len(data) > 0:
                data_bytes = bytes(data)
                is_svg = (
                    b"<svg" in data_bytes[:100].lower()
                    or b"xml" in data_bytes[:100].lower()
                )

                if is_svg:
                    self.icon_widget.load(data)
                    renderer = self.icon_widget.renderer()
                    if renderer and renderer.isValid():
                        self.icon_widget.show()
                        self.image_label.hide()
                        try:
                            cache_path = self._get_cache_path(".svg")
                            with open(cache_path, "wb") as f:
                                f.write(data_bytes)
                        except Exception:
                            pass
                        self._save_successful_source()
                        logger.info(
                            f"Icon loaded successfully for {self.pair} "
                            f"from {self._icon_sources_to_try[self._icon_source_index][1]}"
                        )
                    else:
                        self._try_next_icon_source()
                else:
                    from PyQt6.QtGui import QPixmap

                    pixmap = QPixmap()
                    if pixmap.loadFromData(data_bytes):
                        self.image_label.setPixmap(pixmap)
                        self.image_label.show()
                        self.icon_widget.hide()

                        ext = ".png"
                        if data_bytes.startswith(b"\xff\xd8"):
                            ext = ".jpg"

                        try:
                            cache_path = self._get_cache_path(ext)
                            with open(cache_path, "wb") as f:
                                f.write(data_bytes)
                        except Exception:
                            pass
                        self._save_successful_source()
                        logger.info(
                            f"Icon loaded successfully for {self.pair} "
                            f"from {self._icon_sources_to_try[self._icon_source_index][1]}"
                        )
                    else:
                        logger.warning(
                            f"Failed to load pixmap from data for {self.pair} ({len(data)} bytes)"
                        )
                        self._try_next_icon_source()
            else:
                logger.warning(f"Empty icon data received for {self.pair}")
                self._try_next_icon_source()
        else:
            logger.warning(
                f"Icon download failed for {self.pair}: {reply.errorString()}"
            )
            self._try_next_icon_source()
        reply.deleteLater()

    def _try_next_icon_source(self):
        self._icon_source_index += 1
        if self._icon_source_index < len(self._icon_sources_to_try):
            QTimer.singleShot(100, self._load_icon)
        else:
            self.icon_widget.hide()
            self.image_label.hide()
            logger.warning(f"All icon sources failed for {self.pair}")

    def _save_successful_source(self):
        if not self._icon_sources_to_try or self._icon_source_index >= len(
            self._icon_sources_to_try
        ):
            return

        from config.settings import get_settings_manager

        settings_manager = get_settings_manager()
        source_name = self._icon_sources_to_try[self._icon_source_index][1]

        if not hasattr(settings_manager, "_successful_icon_sources"):
            settings_manager._successful_icon_sources = {}

        symbol = self.pair.split("-")[0].lower()
        settings_manager._successful_icon_sources[symbol] = source_name

    @property
    def _color_up(self):
        from config.settings import get_settings_manager

        settings = get_settings_manager().settings
        return "#4CAF50" if settings.color_schema == "standard" else "#F44336"

    @property
    def _color_down(self):
        from config.settings import get_settings_manager

        settings = get_settings_manager().settings
        return "#F44336" if settings.color_schema == "standard" else "#4CAF50"

    def update_price(self, price: str, trend: str, color: str):
        if isinstance(price, str):
            display_price = price
        else:
            from core.utils import format_price

            display_price = format_price(price)

        display_text = f"{display_price} {trend}" if trend else display_price
        self.price_label.setText(display_text)
        self._price_color = color
        self._last_price_text = display_text
        self._last_price_color = color
        self.price_label.setStyleSheet(
            f"font-size: {self._price_font_size()}px; font-weight: 600; background: transparent; color: {color};"
        )

    def set_connection_state(self, state: str):
        if state == "connected":
            if self._last_price_text:
                self.price_label.setText(self._last_price_text)
                if self._last_price_color:
                    self.price_label.setStyleSheet(
                        f"font-size: {self._price_font_size()}px; font-weight: 600; background: transparent; color: {self._last_price_color};"
                    )
            return

        display_color = "#333333" if self._theme_mode == "light" else "#FFFFFF"

        if self._current_percentage.startswith("+"):
            display_color = self._color_up
        elif self._current_percentage.startswith("-"):
            display_color = self._color_down

        style = f"font-size: 11px; font-weight: 500; color: {display_color};"
        text = _("Connecting...")

        if state == "reconnecting":
            text = _("Reconnecting...")
        elif state == "disconnected":
            text = _("Disconnected")
        elif state == "failed":
            text = _("Connection Failed")

        self.price_label.setText(text)
        self.price_label.setStyleSheet(style)

    def _price_font_size(self) -> int:
        from config.settings import get_settings_manager

        settings = get_settings_manager().settings
        try:
            size = int(getattr(settings, "price_font_size", 16))
        except (TypeError, ValueError):
            size = 16
        return max(12, min(size, 22))

    def refresh_appearance(self):
        color = getattr(self, "_price_color", None)
        if color:
            self.price_label.setStyleSheet(
                f"font-size: {self._price_font_size()}px; font-weight: 600; background: transparent; color: {color};"
            )
        else:
            self.price_label.setStyleSheet(
                f"font-size: {self._price_font_size()}px; font-weight: 600; background: transparent;"
            )
        self._card_chart_cache = {}
        self._fetch_card_chart()
        self.refresh_style()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bg = QColor(0,0,0) if getattr(self,'_alert_name_red',False) else QColor('#454545')
        painter.setPen(bg)
        painter.setBrush(bg)
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 8, 8)

    def refresh_style(self):
        from config.settings import get_settings_manager

        settings = get_settings_manager().settings


        try:
            pct_val = float(self._current_percentage.strip("%").replace("+", ""))
        except (ValueError, AttributeError):
            pct_val = 0.0


        is_up = pct_val > 0
        base_color = self._color_up if is_up else self._color_down

        ratio = min(abs(pct_val) / 10.0, 1.0)
        opacity = 0.10 + (ratio * 0.30)

        c = QColor(base_color)
        r, g, b = c.red(), c.green(), c.blue()

        bg_color = "#454545"

        self.setStyleSheet(
            f"CryptoCard {{ background-color: {bg_color}; "
            f"border: 1px solid rgba(255,255,255,0.18); border-radius: 10px; }} CryptoCard QWidget {{ background: transparent; }} CryptoCard QLabel {{ background: transparent; }}"
        )

    def update_percentage(self, percentage: str):
        self._current_percentage = percentage
        self.refresh_style()

    def reset_data(self):
        self._current_percentage = "0.00%"
        self.price_label.setText(_("Loading..."))
        self.price_label.setStyleSheet(
            f"font-size: {self._price_font_size()}px; font-weight: 600; background: transparent;"
        )
        self._hover_data = {"high": "0", "low": "0", "quote_volume": "0"}
        self._chart_cache = {}
        self._card_chart_cache = {}
        self.sparkline.set_candles([])
        self.refresh_style()

    def set_edit_mode(self, enabled: bool):
        self._edit_mode = enabled
        self.remove_btn.setVisible(enabled)

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.pair.startswith("chain:"):
                parts = self.pair.split(":")
                if len(parts) >= 3:
                    net = parts[1]
                    addr = parts[2]
                    url = f"https://dexscreener.com/{net}/{addr}"
                    QDesktopServices.openUrl(QUrl(url))
            else:
                self.double_clicked.emit(self.pair)
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event: QContextMenuEvent):
        from qfluentwidgets import Action, RoundMenu

        menu = RoundMenu(parent=self)

        add_alert_action = Action(FIF.RINGER, _("Add Alert..."), self)
        add_alert_action.triggered.connect(
            lambda: self.add_alert_requested.emit(self.pair)
        )
        menu.addAction(add_alert_action)

        view_alerts_action = Action(FIF.VIEW, _("View Alerts"), self)
        view_alerts_action.triggered.connect(
            lambda: self.view_alerts_requested.emit(self.pair)
        )
        menu.addAction(view_alerts_action)

        menu.addSeparator()

        open_browser_action = Action(FIF.GLOBE, _("Open in Browser"), self)
        open_browser_action.triggered.connect(
            lambda: self.browser_opened_requested.emit(self.pair)
        )
        menu.addAction(open_browser_action)

        remove_action = Action(FIF.DELETE, _("Remove Pair"), self)
        remove_action.triggered.connect(lambda: self.remove_clicked.emit(self.pair))
        menu.addAction(remove_action)

        menu.exec(event.globalPos())

    @staticmethod
    def _period_interval(period):
        mapping = {
            "1m": ("1m", 48),
            "5m": ("5m", 48),
        "10m": ("5m", 96),
            "15m": ("15m", 48),
            "1h": ("1h", 48),
        }
        return mapping.get(str(period).lower(), ("5m", 48))

    @staticmethod
    def _merge_candles(candles):
        return [(a[0], max(a[1], b[1]), min(a[2], b[2]), b[3]) for a, b in zip(candles[0::2], candles[1::2])]

    def showEvent(self, event):
        super().showEvent(event)
        self._fetch_card_chart()

    def refresh_card_chart(self):
        self._card_chart_cache = None
        self._fetch_card_chart()

    def _on_sparkline_clicked(self):
        if getattr(self, "_display_mode", "normal") == "minimal":
            return
        from config.settings import get_settings_manager
        manager = get_settings_manager()
        settings = manager.settings
        normal = getattr(settings, "normal_display", None)
        current = normal.card_kline_period if normal is not None else settings.card_kline_period
        period = next_card_kline_period(current)
        if normal is not None:
            normal.card_kline_period = period
        settings.card_kline_period = period
        settings.card_kline_period_v2 = True
        manager.save()
        self.refresh_card_chart()
        self.card_kline_period_changed.emit(period)

    def _fetch_card_chart(self):
        if not self.isVisible():
            return

        import time

        from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal

        from config.settings import get_settings_manager

        settings = get_settings_manager().settings
        period = normalize_card_kline_period(getattr(settings, "card_kline_period", "5m"), migrated=True)
        source = getattr(settings, "data_source", "")
        cache = self._card_chart_cache or {}
        ttl = getattr(settings, "chart_cache_ttl", 300)
        if (
            cache.get("data")
            and cache.get("period") == period
            and cache.get("source") == source
            and time.time() - cache.get("timestamp", 0) < ttl
        ):
            self.sparkline.set_candles(cache["data"])
            return

        interval, limit = self._period_interval(period)

        class CardWorkerSignals(QObject):
            data_ready = pyqtSignal(list)

        class CardKlineRunnable(QRunnable):
            def __init__(self, exchange_name, pair):
                super().__init__()
                self.signals = CardWorkerSignals()
                self.exchange_name = exchange_name
                self.pair = pair

            def _create_source_client(self):
                source = (self.exchange_name or "").upper()

                if source in {
                    "BINANCE",
                    "BINANCE_MARK",
                    "GATE",
                    "GATE_MARK",
                    "OKX",
                    "OKX_MARK",
                }:
                    from core.unified_client import UnifiedExchangeClient

                    return UnifiedExchangeClient(source, None)

                from core.exchange_factory import ExchangeFactory

                return ExchangeFactory.create_client(None)

            def run(self):
                client = None
                try:
                    client = self._create_source_client()
                    klines = client.fetch_klines(self.pair, interval, limit)
                    if not klines:
                        self.signals.data_ready.emit([])
                    else:
                        self.signals.data_ready.emit(
                            [(float(k["open"]), float(k["high"]), float(k["low"]), float(k["close"])) for k in klines]
                        )
                except Exception:
                    self.signals.data_ready.emit([])
                finally:
                    if client:
                        try:
                            if hasattr(client, "close"):
                                client.close()
                            if hasattr(client, "stop"):
                                client.stop()
                        except Exception:
                            pass

        runnable = CardKlineRunnable(source, self.pair)
        runnable.signals.data_ready.connect(
            lambda data, p=period, s=source: self._on_card_chart_data(data, p, s)
        )
        QThreadPool.globalInstance().start(runnable)

    def _on_card_chart_data(self, data, period, source):
        import time

        from config.settings import get_settings_manager

        if not data:
            return
        settings = get_settings_manager().settings
        if getattr(settings, "card_kline_period", "24h") != period:
            return
        if getattr(settings, "data_source", "") != source:
            return
        if period == "10m":
            data = self._merge_candles(data)
        self._card_chart_cache = {
            "timestamp": time.time(),
            "data": data,
            "period": period,
            "source": source,
        }
        self.sparkline.set_candles(data)

    def _fetch_history_data(self):
        import time

        from PyQt6.QtCore import QObject, QRunnable, QThreadPool, pyqtSignal

        from config.settings import get_settings_manager

        settings = get_settings_manager().settings
        current_period = settings.kline_period.upper()
        current_source = (settings.data_source or "").upper()
        cache_ttl = settings.chart_cache_ttl
        now = time.time()

        if self._chart_cache:
            cached_period = self._chart_cache.get("period", "24H")
            cached_source = self._chart_cache.get("source", "")
            if (now - self._chart_cache.get("timestamp", 0) < cache_ttl) and (
                cached_period == current_period and cached_source == current_source
            ):
                data = self._chart_cache.get("data", [])
                if data:
                    self.hover_card.update_chart(data, current_period)
                    return

        self.hover_card.set_chart_loading()

        if not settings.hover_show_chart:
            return

        exchange = settings.data_source

        class WorkerSignals(QObject):
            data_ready = pyqtSignal(list, str, str, str)

        class KlineRunnable(QRunnable):
            def __init__(self, exchange_name, pair):
                super().__init__()
                self.signals = WorkerSignals()
                self.exchange_name = exchange_name
                self.pair = pair

            def _create_source_client(self):
                source = (self.exchange_name or "").upper()

                if source in {
                    "BINANCE",
                    "BINANCE_MARK",
                    "GATE",
                    "GATE_MARK",
                    "OKX",
                    "OKX_MARK",
                }:
                    from core.unified_client import UnifiedExchangeClient

                    return UnifiedExchangeClient(source, None)

                from core.exchange_factory import ExchangeFactory

                return ExchangeFactory.create_client(None)

            def run(self):
                client = None
                try:
                    from config.settings import get_settings_manager

                    client = self._create_source_client()

                    settings = get_settings_manager().settings
                    period_setting = settings.kline_period
                    interval = "30m"
                    limit = 48

                    interval, limit = CryptoCard._period_interval(period_setting)

                    klines = client.fetch_klines(self.pair, interval, limit)

                    if not klines:
                        self.signals.data_ready.emit(
                            [], "No data", self.exchange_name, period_setting.upper()
                        )
                    else:
                        closes = [k["close"] for k in klines]
                        self.signals.data_ready.emit(
                            closes, "", self.exchange_name, period_setting.upper()
                        )

                except Exception as e:
                    self.signals.data_ready.emit([], str(e), self.exchange_name, "")

                finally:
                    if client:
                        try:
                            if hasattr(client, "close"):
                                client.close()
                            if hasattr(client, "stop"):
                                client.stop()
                        except Exception:
                            pass

        runnable = KlineRunnable(exchange, self.pair)
        runnable.signals.data_ready.connect(self._on_kline_data_ready)
        QThreadPool.globalInstance().start(runnable)

    def _on_kline_data_ready(
        self, data: list, error: str, source: str = "", period: str = ""
    ):
        import time

        from config.settings import get_settings_manager

        settings = get_settings_manager().settings
        current_period = settings.kline_period.upper()
        current_source = (settings.data_source or "").upper()

        # Ignore stale async results returned after source/period has changed.
        if source and source.upper() != current_source:
            return
        if period and period.upper() != current_period:
            return

        if data and not error:
            self._chart_cache = {
                "timestamp": time.time(),
                "data": data,
                "period": current_period,
                "source": current_source,
            }
            if self.hover_card.isVisible():
                self.hover_card.update_chart(data, current_period)
        else:
            if self.hover_card.isVisible():
                self.hover_card.update_chart([], current_period, error)
