from PyQt6.QtWidgets import QVBoxLayout, QWidget
from qfluentwidgets import ScrollArea, SettingCardGroup

from core.i18n import _
from ui.widgets.setting_cards import (
    DisplayModeSettingCard,
    DisplaySettingCard,
    HoverSettingCard,
    LanguageSettingCard,
)


class AppearancePage(QWidget):
    """Appearance settings page."""

    def __init__(self, settings_group, parent=None):
        super().__init__(parent)
        self.settings_group = settings_group
        self._setup_ui()

    def _setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)

        # Scroll Area
        self.scroll = ScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self.scroll_content = QWidget()
        self.scroll_content.setStyleSheet("background: transparent;")
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(30, 30, 30, 30)
        self.scroll_layout.setSpacing(20)

        # Display mode (global) plus theme/language
        self.mode_group = SettingCardGroup(_("Display Mode"), self.scroll_content)
        self.display_mode_card = DisplayModeSettingCard(self.mode_group)
        self.mode_group.addSettingCard(self.display_mode_card)
        from ui.widgets.setting_cards import ThemeSettingCard

        self.theme_card = ThemeSettingCard(self.mode_group)
        self.mode_group.addSettingCard(self.theme_card)
        self.language_card = LanguageSettingCard(self.mode_group)
        self.mode_group.addSettingCard(self.language_card)
        self.scroll_layout.addWidget(self.mode_group)

        # Normal mode settings (independent)
        self.normal_group = SettingCardGroup(_("Normal Mode Settings"), self.scroll_content)
        self.normal_display_card = DisplaySettingCard(self.normal_group, show_display_mode=False)
        self.normal_group.addSettingCard(self.normal_display_card)
        self.normal_hover_card = HoverSettingCard(self.normal_group)
        self.normal_group.addSettingCard(self.normal_hover_card)
        self.scroll_layout.addWidget(self.normal_group)

        # Minimal mode settings (independent)
        self.minimal_group = SettingCardGroup(_("Minimal Mode Settings"), self.scroll_content)
        self.minimal_display_card = DisplaySettingCard(self.minimal_group, show_display_mode=False)
        self.minimal_group.addSettingCard(self.minimal_display_card)
        self.minimal_hover_card = HoverSettingCard(self.minimal_group)
        self.minimal_group.addSettingCard(self.minimal_hover_card)
        self.scroll_layout.addWidget(self.minimal_group)

        # Compatibility aliases
        self.display_card = self.normal_display_card
        self.hover_card = self.normal_hover_card
        self.scroll_layout.addStretch(1)

        self.scroll.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll)
