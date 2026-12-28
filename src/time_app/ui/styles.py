"""Application styling: compact, modern, Windows-native feeling.

A single Fusion style plus a light/dark QSS sheet keeps the look consistent
across Windows 10/11 without heavyweight custom widgets.
"""
from __future__ import annotations

ACCENT = "#2F6FED"
ACCENT_HOVER = "#4A83F0"
DANGER = "#D64545"
DANGER_HOVER = "#E05555"

_BASE_QSS = """
* {{
    font-family: "Segoe UI", "Segoe UI Variable", system-ui, sans-serif;
}}
QMainWindow, QDialog {{
    min-width: 380px;
}}
#headerTitle {{
    font-size: 22px;
    font-weight: 600;
}}
#headerTagline {{
    font-size: 11px;
    {tagline_color};
}}
#clockLabel {{
    font-size: 26px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
}}
#dateLabel {{
    font-size: 11px;
}}
#card {{
    {card_border}
    border-radius: 10px;
}}
#cardTitle {{
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.4px;
}}
QPushButton {{
    border: none;
    border-radius: 6px;
    padding: 7px 14px;
    font-size: 13px;
    {button_bg}
}}
QPushButton:hover {{ background: {button_hover}; }}
QPushButton:pressed {{ background: {button_pressed}; }}
QPushButton:disabled {{ color: {disabled_fg}; background: transparent; {button_border} }}
QPushButton#primary {{
    background: {accent};
    color: #FFFFFF;
    font-weight: 600;
}}
QPushButton#primary:hover {{ background: {accent_hover}; }}
QPushButton#primary:pressed {{ background: {accent_pressed}; }}
QPushButton#primary:disabled {{ background: {disabled_accent}; color: {disabled_fg}; }}
QPushButton#danger {{
    background: {danger};
    color: #FFFFFF;
    font-weight: 600;
}}
QPushButton#danger:hover {{ background: {danger_hover}; }}
QToolButton#segment {{
    {button_bg}
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 13px;
}}
QToolButton#segment:hover {{ background: {button_hover}; }}
QToolButton#segment:pressed {{ background: {button_pressed}; }}
QToolButton#segment:checked {{
    background: {accent};
    color: #FFFFFF;
    font-weight: 600;
}}
QLineEdit, QSpinBox, QTimeEdit, QComboBox {{
    {field_border}
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 13px;
    {field_bg}
    selection-background-color: {accent};
}}
QLineEdit:focus, QSpinBox:focus, QTimeEdit:focus, QComboBox:focus {{
    border: 1px solid {accent};
}}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    {field_border}
    {field_bg}
    border-radius: 6px;
    selection-background-color: {accent};
    selection-color: #FFFFFF;
    outline: none;
}}
QSpinBox::up-button, QSpinBox::down-button,
QTimeEdit::up-button, QTimeEdit::down-button {{ width: 16px; }}
QCheckBox, QRadioButton {{
    spacing: 8px;
    font-size: 13px;
}}
QCheckBox::indicator, QRadioButton::indicator {{ width: 16px; height: 16px; }}
QLabel#statusChip {{
    border-radius: 9px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 600;
    color: #FFFFFF;
}}
QLabel#statusChip[state="inactive"] {{ background: {chip_inactive}; }}
QLabel#statusChip[state="active"] {{ background: {accent}; }}
QLabel#statusChip[state="warning"] {{ background: {warning}; }}
QLabel#hintLabel {{
    font-size: 11px;
    {hint_fg}
}}
QLabel#infoValue {{ font-size: 13px; font-weight: 600; }}
QLabel#errorLabel {{ color: {danger}; font-size: 11px; }}
QMenu {{
    {field_border}
    {menu_bg}
    border-radius: 8px;
    padding: 6px 2px;
}}
QMenu::item {{
    padding: 6px 26px 6px 14px;
    border-radius: 4px;
    font-size: 13px;
}}
QMenu::item:selected {{ background: {accent}; color: #FFFFFF; }}
QMenu::separator {{
    height: 1px;
    margin: 5px 8px;
    background: {separator};
}}
QToolTip {{
    {field_border}
    {menu_bg}
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 12px;
}}
"""

_LIGHT = dict(
    tagline_color="color: #6B7280",
    card_border="background: #FFFFFF; border: 1px solid #E3E7EE;",
    button_bg="background: #EEF1F6; color: #1F2733; border: 1px solid #E3E7EE;",
    button_hover="#E4E9F1",
    button_pressed="#D8DEE9",
    button_border="border: 1px solid #E3E7EE;",
    disabled_fg="#9AA3AF",
    accent=ACCENT,
    accent_hover=ACCENT_HOVER,
    accent_pressed="#2A61CE",
    disabled_accent="#B7C7EA",
    danger=DANGER,
    danger_hover=DANGER_HOVER,
    field_border="border: 1px solid #D4DAE3; background: #FFFFFF; color: #1F2733;",
    field_bg="background: #FFFFFF;",
    chip_inactive="#9AA3AF",
    warning="#E08A00",
    hint_fg="color: #6B7280;",
    menu_bg="background: #FFFFFF;",
    separator="#E3E7EE;",
)

_DARK = dict(
    tagline_color="color: #8B95A5",
    card_border="background: #1C2433; border: 1px solid #2A3547;",
    button_bg="background: #242F42; color: #E5EAF2; border: 1px solid #2F3B50;",
    button_hover="#2B384E",
    button_pressed="#33415A",
    button_border="border: 1px solid #2A3547;",
    disabled_fg="#66718A",
    accent=ACCENT,
    accent_hover=ACCENT_HOVER,
    accent_pressed="#2A61CE",
    disabled_accent="#31435F",
    danger=DANGER,
    danger_hover=DANGER_HOVER,
    field_border="border: 1px solid #33405A; background: #141B27; color: #E5EAF2;",
    field_bg="background: #141B27;",
    chip_inactive="#66718A",
    warning="#D98E04",
    hint_fg="color: #8B95A5;",
    menu_bg="background: #1C2433;",
    separator="#2A3547;",
)


def build_qss(dark: bool) -> str:
    values = _DARK if dark else _LIGHT
    return _BASE_QSS.format(**values)


def is_dark(app) -> bool:
    """Effective dark-mode check honoring Qt's colorScheme detection."""
    try:
        hints = app.styleHints()
        scheme = hints.colorScheme()
        if scheme is not None:
            from PySide6.QtCore import Qt
            return scheme == Qt.ColorScheme.Dark
    except (AttributeError, RuntimeError):  # older Qt or offscreen platforms
        pass
    return False


def apply_theme(app, theme: str) -> None:
    """Apply a theme by name ('system', 'light', 'dark')."""
    try:
        from PySide6.QtWidgets import QStyleFactory
        app.setStyle(QStyleFactory.create("Fusion"))
    except Exception:  # noqa: BLE001 - styling must never crash startup
        pass
    if theme == "dark":
        dark = True
    elif theme == "light":
        dark = False
    else:
        dark = is_dark(app)
    app.setStyleSheet(build_qss(dark))


def connect_theme_changes(app, callback) -> None:
    """Watch the OS color scheme (when Qt supports it) and re-apply."""
    try:
        app.styleHints().colorSchemeChanged.connect(callback)
    except (AttributeError, RuntimeError):
        pass
