# -- Main Window --
# Uses palette roles so that it follows the light or dark theme of the system
MAIN_TAB_STYLESHEET = """
QTabWidget::pane {
    border: none;
    border-top: 1px solid palette(mid);
}
QTabBar {
    font-size: 12px;
}
QTabBar::tab {
    padding: 8px 30px 8px 18px;
    margin: 4px 2px 0 2px;
    color: palette(text);
    background: transparent;
    border: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}
QTabBar::close-button {
    margin: 4px;
    subcontrol-origin: padding;
    position: relative;
    subcontrol-position: left center;
}
QTabBar::tab:hover:!selected {
    background: palette(midlight);
}
QTabBar::tab:selected {
    font-weight: 600;
    background: palette(base);
    border-bottom: 3px solid palette(highlight);
}
QToolButton#tabCloseButton {
    border: none;
    border-radius: 4px;
    background: transparent;
    color: palette(text);
    font-size: 16px;
}
QToolButton#tabCloseButton:hover {
    background: palette(mid);
}
"""
