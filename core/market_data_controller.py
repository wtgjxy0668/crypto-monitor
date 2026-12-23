import logging
import threading
import time

from PyQt6.QtCore import QObject, pyqtSignal

from config.settings import get_settings_manager
from core.alert_manager import get_alert_manager
from core.exchange_factory import ExchangeFactory
from core.models import TickerData
from core.price_tracker import PriceState, PriceTracker

logger = logging.getLogger(__name__)


class MarketDataController(QObject):
    """
    Controller for managing market data, signals, and alerts.
    Decouples data logic from the UI.
    """

    ticker_updated = pyqtSignal(str, object)  # pair, PriceState
    connection_status_changed = pyqtSignal(bool, str)  # connected, message
    connection_state_changed = pyqtSignal(str, str, int)  # state, message, retry_count
    data_source_changed = pyqtSignal()

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._settings_manager = get_settings_manager()
        self._seed_inflight=set(); self._seed_last_attempt={}; self._seed_generation=0
        self._price_tracker = PriceTracker()
        self._alert_manager = get_alert_manager()
        self._exchange_client = None

        self._init_client()

    def _init_client(self):
        """Initialize or re-initialize the exchange client."""
        # Stop existing client
        if self._exchange_client:
            self._disconnect_signals()
            # Safe cleanup
            old_client = self._exchange_client
            old_client.stopped.connect(old_client.deleteLater)
            old_client.stop()
            self._exchange_client = None

        # Create new client
        self._exchange_client = ExchangeFactory.create_client(self)

        # Connect signals
        self._exchange_client.ticker_updated.connect(self._on_ticker_update)
        self._exchange_client.connection_status.connect(self.connection_status_changed)
        self._exchange_client.connection_state_changed.connect(self.connection_state_changed)

        logger.info(f"Initialized exchange client: {self._exchange_client.__class__.__name__}")

    def _disconnect_signals(self):
        """Disconnect signals from the current client."""
        if self._exchange_client:
            try:
                self._exchange_client.ticker_updated.disconnect(self._on_ticker_update)
                self._exchange_client.connection_status.disconnect(self.connection_status_changed)
                self._exchange_client.connection_state_changed.disconnect(
                    self.connection_state_changed
                )
            except (TypeError, RuntimeError):
                pass

    def start(self):
        """Start data fetching."""
        self.reload_pairs()

    def stop(self):
        """Stop data fetching."""
        if self._exchange_client:
            self._exchange_client.stop()

    def reload_pairs(self):
        """Reload pairs from settings and subscribe."""
        pairs = self._settings_manager.settings.crypto_pairs
        if self._exchange_client and pairs:
            self._exchange_client.subscribe(pairs)
        for _p in pairs: self._maybe_seed_rolling(_p)

    def _maybe_seed_rolling(self, pair):
        items=self._settings_manager.get_alerts_for_pair(pair)
        def val(a,k,d=None): return a.get(k,d) if isinstance(a,dict) else getattr(a,k,d)
        if not any(val(a,'enabled',True) and val(a,'alert_type')=='price_change_pct_5m' and val(a,'pair',pair)==pair for a in items): return
        if not self._alert_manager.needs_rolling_seed(pair): return
        now=time.monotonic()
        if pair in self._seed_inflight or now-self._seed_last_attempt.get(pair,-999)<60: return
        client=self._exchange_client
        if client is None or not hasattr(client,'fetch_klines'): return
        self._seed_inflight.add(pair); self._seed_last_attempt[pair]=now; generation=self._seed_generation
        def work():
            try:
                rows=client.fetch_klines(pair,'1m',8) or []; now_ts=time.time(); points=[]
                for r in rows:
                    if not isinstance(r,dict): continue
                    ts=float(r.get('timestamp',0))/1000.0+60.0
                    if ts<=now_ts+2: points.append((ts,float(r.get('close',0))))
                if generation==self._seed_generation and client is self._exchange_client:
                    self._alert_manager.seed_price_history(pair,points)
            except Exception as e: logger.debug('rolling seed failed %s: %s',pair,e)
            finally: self._seed_inflight.discard(pair)
        threading.Thread(target=work,daemon=True).start()

    def _on_ticker_update(self, pair: str, data: TickerData):
        self._maybe_seed_rolling(pair)
        """Handle ticker update from exchange."""
        # Update price tracker
        state = self._price_tracker.update_price(pair, data)

        # Check price alerts
        self._alert_manager.check_alerts(pair, state.current_price, state.percentage)

        # Emit signal for UI
        self.ticker_updated.emit(pair, state)

    def set_data_source(self):
        self._seed_generation+=1; self._seed_last_attempt.clear()
        logger.info("Data source changed, switching client...")
        self._alert_manager.reset()
        self._price_tracker.clear_all()
        self._init_client()
        self.reload_pairs()
        self.data_source_changed.emit()

    def set_proxy(self):
        """Handle proxy configuration change."""
        if self._exchange_client:
            self._exchange_client.reconnect()

    def get_price_state(self, pair: str) -> PriceState | None:
        """Get current price state for a pair."""
        return self._price_tracker.get_state(pair)

    def clear_pair_data(self, pair: str):
        """Clear data for a specific pair."""
        self._price_tracker.clear_pair(pair)

    def get_current_price(self, pair: str) -> float:
        """Get current price for a pair (for alerts)."""
        state = self._price_tracker.get_state(pair)
        return state.current_price if state else 0.0
