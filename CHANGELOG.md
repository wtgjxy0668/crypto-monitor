# Changelog

All notable changes to this project will be documented in this file.

## [0.5.38] - 2026-12-25

- 同步交易对：卡片上删/加交易对后同步更新复用的设置窗口列表并持久化；每次打开设置按当前交易对刷新，设置保存不再用旧列表覆盖卡片新品种。

## [0.5.37] - 2026-12-24

- 全窗口一个颜色：主窗口/工具栏/分页/K线图表区统一中灰 #454545，提醒卡纯黑；工具栏与分页文字图标改白色，卡片留 subtle 边框。悬停统计图未改。

## [0.5.36] - 2026-12-23

- 去掉名字区/价格区白色底条：除K线图表区保持白色外，整卡统一默认中灰 #454545、提醒纯黑，名字白字/红字看得清。

## [0.5.35] - 2026-12-23

- 提醒置前固定：提醒未划过恢复前钉死第一页第一个，自动轮播暂停、手动翻页/滚轮不切走，划过后恢复原页码与轮播。默认卡片底色改中灰 #454545、名字白字，提醒仍纯黑红字，划过恢复中灰。

## [0.5.34] - 2026-12-23

### Fixed

- **Alert card black background**: paintEvent now fills black while alert is active (grey-white paint previously covered the black stylesheet, only the red symbol name showed).
- **Alert pair to front**: front-ordering now applies in _update_cards_display, so the alerting pair really moves to first position/page and stays across price refreshes until hovered.

## [0.5.33] - 2026-12-23

### Fixed

- **5-minute change alert**: On startup, pair add, alert enable or data-source switch, recent 1-minute mark-price candles are fetched in the background to seed the 5-minute reference price, so alerts can fire immediately instead of waiting 5 minutes; fetch failure falls back to accumulating live prices.
- **Gate reconnect**: Fixed reconnected Gate sockets not resubscribing (stale price stuck until restart); every reconnect now resubscribes all pairs, with existing zombie detection and backoff.
- **Alert card**: Alerting pair moves to the front (first page) until hovered, then original order/page restore; card turns black with red symbol name, price colors unchanged, symbol size/position unchanged (no shift).

## [0.5.32] - 2026-12-22

### Fixed

- **5-minute change alert**: Notification now states 5-minute rise/fall over the set threshold with current price, actual 5-minute change and the price 5 minutes ago; list display and edit backfill for this alert type fixed; switching data source clears price history.
- **Alert highlight**: Card symbol name now shows red background with black text on alert, restored on hover.

## [0.5.31] - 2026-12-22

### Changed

- **Cards**: Card, border and chart area now share the exact same pale gray-white (#f5f5f5) with no visible boundary.

## [0.5.30] - 2026-12-22

### Changed

- **Cards**: Whole card now uses a uniform pale gray-white background; it no longer turns pale pink/green with price moves.
- **Settings**: Reuse the settings window instead of recreating it on every open, fixing lag and crashes.

## [0.5.29] - 2026-12-22

### Changed

- **Alerts**: When system notifications are off, alerts no longer pop up but still play the alert sound per sound_mode.

## [0.5.28] - 2026-12-22

### Changed

- **Cards**: Card candlestick chart background is now a uniform pale gray-white (#f5f5f5).

## [0.5.27] - 2026-12-22

### Changed

- **Cards**: Removed the card candlestick chart background fill, restoring the original look.

## [0.5.26] - 2026-12-22

### Changed

- **Cards**: Card candlestick chart background changed back to a light tone, slightly darker than the card background (#e6e6e6).

## [0.5.25] - 2026-12-22

### Changed

- **Cards**: Card candlestick chart background changed from dark gray to dark blue-gray (#1e2a3a).

## [0.5.24] - 2026-12-22

### Added

- **Alerts**: New "every 5 minutes rises/falls X%" alert type (rolling 5-minute window, absolute change, repeat cooldown and one-shot disable as before), a System Notifications on/off switch in settings (off suppresses system notifications only), and triggered alerts turn the card name red until the mouse hovers over that card.

## [0.5.23] - 2026-12-22

### Changed

- **UI**: Card mini chart period now also includes 10 minutes (1/5/10/15 minutes or 1 hour; the 10-minute period merges pairs of 5-minute candles into 48 candles), and the card chart area now has a dark gray background.

## [0.5.22] - 2026-12-21

### Fixed

- **UI**: Card mini chart now draws all 48 candles in the existing chart width (1px bodies and wicks, no width-based merging) and the chart is shorter (20px).

## [0.5.21] - 2026-12-21

### Changed

- **UI**: Card mini chart period is now 1/5/15 minutes or 1 hour with 48 candles and a taller chart; clicking the card chart cycles the period and saves it. Old range values migrate automatically.

## [0.5.20] - 2026-12-21

### Changed

- **UI**: Card mini chart candlesticks are denser: up to 60 candles are drawn (fetched klines are drawn in full instead of being thinned to 36), with body width scaled to the available width (minimum 1px), 1px wicks and a small gap between candles. Hover chart, minimal mode and color schema behavior are unchanged.

## [0.5.19] - 2026-12-21

### Changed

- **UI**: Card mini chart is now drawn as candlesticks (OHLC wick and body, colored by the color schema) instead of a line; the hover statistics mini chart is unchanged. Removed the card mini chart range setting from the minimal-mode block (normal mode keeps it).

## [0.5.18] - 2026-12-20

### Fixed
- Fixed crash when switching display mode: settings save referenced undefined `new_schema` instead of `new_scheme`, aborting before display changes were applied.
- Removed hover-card settings from the minimal-mode block (normal mode keeps them); minimal mode continues to show no hover card.
- Smoke test now walks the full flow: open settings, switch to minimal, save/apply, reopen, switch back to normal, save/apply and close, asserting card mode/size, independent per-mode settings and hover-card section presence.

## [0.5.17] - 2026-12-20

### Fixed

- **UI**: Fixed the Display Mode options not showing in Appearance settings: the card put its options into a new layout on a view that already had one, so expanding it showed nothing. Normal Mode and Minimal Mode are now two always-visible selectable boxes side by side, with the current mode highlighted; saving applies the switch. The release smoke test now asserts both boxes exist, are visible, and switch the selected mode when clicked.

## [0.5.16] - 2026-12-20

### Fixed

- **UI**: Fixed a crash when opening Settings: the show_display_mode parameter had been added to ProxySettingCard instead of DisplaySettingCard, so building the Appearance page raised TypeError. Old settings.json files without normal_display/minimal_display, or with fields of the wrong type, now fall back to defaults instead of crashing. The release smoke test now instantiates and shows the real SettingsWindow (offscreen) before packaging.

## [0.5.15] - 2026-12-20

### Changed

- **UI**: Normal and Minimal modes now have separate settings blocks in Appearance, each with its own complete set of display settings (window width, price font size, card/statistics mini-chart ranges, hover statistics mini-chart and the other display options), saved independently and applied according to the active mode.

## [0.5.14] - 2026-12-20

### Added

- **UI**: Added a Display Mode setting (Normal / Minimal), switchable anytime without restarting. Minimal shows only the name and price (with direction arrow) on a single, shorter row, with no sparkline and no hover statistics card. Normal keeps the name + sparkline row with the price below.

## [0.5.13] - 2026-12-20

### Fixed

- **Connection**: Fixed cards occasionally staying on "Connecting..." after a reconnect; the heartbeat timer now resets on reconnect, and the last price display is restored when the connection recovers.

## [0.5.12] - 2026-12-20

### Fixed

- **UI**: Fixed the hover statistics card being cut off near the screen edges (including by the taskbar at the bottom); it now flips and clamps within the available screen area on all four sides so it is always fully visible.

## [0.5.11] - 2026-12-19

### Fixed

- **UI**: Redid the margin tightening, icon removal, short names and hover full name on the clean v0.5.4 base; fixed _short_symbol placement that caused a startup AttributeError. Build now runs a smoke test instantiating CryptoCard before packaging.

## [0.5.10] - 2026-12-19

### Fixed
- **Build**: Fixed crypto_card module not packaged; added syntax check and archive verification to build. Fixed _short_symbol indentation error that excluded crypto_card from the package. Supersedes 0.5.7-0.5.9, which had no assets.

## [0.5.6] - 2026-12-19

### Fixed
- **Build**: Fixed startup error No module named ui.widgets.crypto_card in packaged build by adding hiddenimports.


## [0.5.5] - 2026-12-19

### Changed
- **UI**: Tightened all margins and spacing to leave only a little padding.
- **UI**: Removed coin icons from cards; long names show first three letters plus a dot; sparklines aligned.
- **UI**: Hover statistics show the full name first.
- **Settings**: Renamed card vs statistics mini chart options.

## [0.5.4] - 2026-12-19

### Added

- **UI**: Hover card now shows the 24h change.
- **UI**: Price cards show a mini sparkline in the header instead of the percentage label, with a separately configurable card mini chart range.
- **Settings**: Added window width and price font size settings.

### Fixed

- **Gate**: Fixed futures quote volume always showing 0.
- **Settings**: Fixed mouse wheel being captured by combo boxes, spin boxes, and sliders on the settings page.

### Changed

- **Build**: Release builds now only include Windows.

## [0.5.3] - 2026-12-19

### Fixed

- **UI**: Fixed auto scroll not switching the displayed cards. The timer changed the page number but never notified the main window to refresh, so the visible pairs stayed on the first page.

## [0.5.2] - 2026-12-19

### Changed

- **UI**: Tightened the price cards on all four sides without changing font sizes. The window is narrower (160 to 150) and each card is shorter (67 to 53), with less padding inside the card.

## [0.5.1] - 2026-04-10

### Added

- **Data Source**: Added **GATE** real-time source with WebSocket push updates.
- **Data Source**: Added **Swap/Mark** variants for major exchanges: `OKX_MARK`, `BINANCE_MARK`, and `GATE_MARK`.
- **Settings**: Added **UTC+8 (Daily)** price-change basis option (alongside existing 24h rolling and UTC+0 modes).
- **Search**: Extended symbol search endpoints for spot/swap sources across OKX, Binance, and Gate.
- **I18n**: Added translation keys for swap source labels and UTC+8 basis in all supported locales.

### Changed

- **Architecture**: Extended unified source routing to support spot/mark market types with shared client structure.
- **OKX**: Improved swap instrument mapping and alias handling so UI pairs map correctly to `-SWAP` subscriptions.
- **Binance**: Optimized mark stream handling and open-price priming for basis-aware percentage calculation.
- **Gate**: Enhanced futures candle/ticker parsing compatibility for different payload shapes.
- **UI**: Updated data source selector to display localized labels while persisting canonical source values.
- **Chart**: Improved chart fetch path to instantiate source-specific clients for hover mini-chart data.
- **Search**: Normalized OKX/Gate swap symbol display to `BASE-QUOTE` while preserving exchange-native identifiers in raw fields.

### Fixed

- **UI**: Fixed crash when switching source due to passing float directly into Qt text setter.
- **Source Switch**: Fixed stale chart/ticker display after data source changes by resetting state and isolating chart cache behavior.
- **Percentage**: Fixed incorrect or stuck `0.00%` on mark sources by correcting open-price baseline logic.
- **Gate API**: Fixed failed open-price request caused by incompatible parameter combinations.
- **Navigation**: Fixed double-click browser routing so each source opens the correct exchange page instead of falling back to OKX.
- **Navigation**: Fixed OKX swap browser URL generation to avoid duplicate `-swap` suffix and restored locale-aware URL prefix.
- **Settings**: Fixed data source persistence issue where selection could revert to OKX after reopening settings.
- **Core**: Fixed Gate worker daily basis refresh path by adding missing candle row parser in WebSocket worker.
- **UI**: Removed duplicate `auto_scroll_changed` signal declaration in display settings card.
- **Docs**: Updated Chinese user manual with `UTC+8` basis description to keep docs aligned with settings.

## [0.5.0] - 2026-01-12

### Added

- **Feature**: Added **DEX Token Name Search** support to easily find tokens by name or symbol.
- **Feature**: Implemented **Multi-source Icon Fallback** (OKX -> Binance -> CoinGecko) to significantly improve icon coverage.
- **Feature**: Added **UTC+0 Mode** support for DEX tokens price change calculation.

### Changed

- **DEX**: Enhanced mini-charts with 24h High/Low data support.
- **Dev**: Optimized logging system (replaced print with logger) and improved documentation.
- **Docs**: Updated DEX feature documentation and translations.

## [0.4.0] - 2026-01-11

### Added

- **Feature**: Implemented **Unified Exchange Client** with **DEX support** (Raydium via Jupiter API).
- **Feature**: Added **Infrastructure Optimization** with `WorkerController` for safer thread management.
- **Feature**: Added **Active Heartbeats** (Ping/Pong) to WebSocket connections for improved resilience.
- **Feature**: Added **Unit Tests** for AlertManager, Models, and SettingsManager.
- **I18n**: Synced and updated translations across all supported languages.

### Changed

- **Architecture**: Refactored architecture to decouple UI from data modeling.
- **Network**: Optimized connection resilience and zombie connection detection.

### Fixed

- **Installer**: Resolved notification alert failures by adding missing dependencies to the spec file.
- **Installer**: Improved logging initialization and error tracebacks in `notifier.py`.

## [0.3.3] - 2026-01-09

### Added

- **Feature**: Implemented **Configurable Sound Alerts** with chime support.
- **Feature**: Implemented **Price Change Basis** setting (24h Rolling vs UTC-0).
- **Feature**: Implemented **Minimalist View Mode** with robust auto-collapse/expand logic.
- **I18n**: Comprehensive **Internationalization Support** for 8 languages (EN, ZH, ES, FR, DE, RU, JP, PT) with auto-detection.
- **Docs**: Comprehensive **User Manual** update with detailed instructions and screenshots.
- **Docs**: Added **Platform Support Note** to README (Windows focused).
- **Docs**: Added LICENSE file.

### Fixed

- **CI**: Made Inno Setup command detection more robust in build script.
- **Core**: Fixed SyntaxError in binance_client and TypeError in settings_window.
- **UI**: Optimized window height calculation for dynamic content fitting.

## [0.3.2] - 2026-01-08

### Added

- **Feature**: Added **Symbol Search** functionality to easily find and add new cryptocurrency pairs.
- **Feature**: Implemented **Update Checker** with a "Check Update" button in Settings to notify users of new versions.
- **Feature**: Added configurable **Minichart Cache Time** setting (default 1 min) for performance optimization.
- **Feature**: Added **User Manual** documentation to guide users through the application.

### Changed

- **Core**: Refactored `MainWindow` to decouple market data logic into `MarketDataController`.
- **UI**: Refactored `SettingsWindow` to use modular page classes, improving code maintainability.
- **UI**: Refined Settings Navigation sidebar (improved icons and spacing).
- **UI**: Optimized **Minichart** appearance.
- **Notification**: Optimized **Alert** notification content (including current price, percentage change, and better formatting).

### Fixed

- **Fix**: Resolved price display precision issues in mini-charts and notifications (now correctly handles >2 decimal places).
- **Fix**: Fixed integer formatting bug in percentage step notifications.
- **Fix**: Fixed various UI bugs including input field displays and potential crashes.
- **Fix**: Resolved Binance network connection issues regarding proxy usage.

## [0.3.1] - 2026-01-07

### Added

- **UI**: Added a custom hover card for crypto pairs to display 24h stats (High, Low, Vol) with mini price chart.
- **Settings**: Added "Open Log Directory" button in the About section to easily access log files.
- **Workflow**: Automated release workflow now extracts changelogs and names artifacts with version numbers.
- **Dev**: Added Antigravity agent workflow files for better development automation.

### Changed

- **Settings**: Replaced "Open App Directory" with "Open Log Directory" for better debugging utility.

## [0.3.0] - 2026-01-07

### Added

- **Dynamic Background**: Crypto cards now dynamically change background opacity based on price change intensity (up to 40% opacity).
- **Settings**: Added "Dynamic Background" toggle in Display Settings to enable/disable this feature.
- **UI**: Optimized Settings window layout (increased width) and fixed sidebar icon scaling issues.
- **I18n**: Added Chinese translations for dynamic background settings and descriptions.

### Changed

- Improved `CryptoCard` visual feedback mechanism.
