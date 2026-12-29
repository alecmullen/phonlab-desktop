from string import Template

# -- Main Window --
# Uses palette roles so that it follows the light or dark theme of the system
MAIN_TAB_STYLESHEET = Template("""
QTabWidget::pane {
    border: none;
    border-top: 1px solid palette(mid);
}
QTabBar {
    font-size: 13px;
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
""")


# -- Toolbar --
# Dark text in light and dark mode alike, and a clear look for a view that is on
TOOLBAR_STYLE = Template("""
QToolBar QToolButton[viewToggle="true"] {
    background: palette(button);
    border: 1px solid palette(dark);
    border-radius: 4px;
    padding: 2px 6px;
    margin: 1px;
}
QToolBar QToolButton[viewToggle="true"]:hover { 
    background: palette(midlight); 
}
QToolBar QToolButton[viewToggle="true"]:checked {
    background: $highlight;
    border-color: $highlight_secondary;
}
QToolBar QToolButton[viewToggle="true"]:disabled { color: $text_disabled; }
QToolBar QToolButton[viewToggle="true"][popupMode="1"] { padding-right: 18px; }
QToolBar QToolButton[viewToggle="true"]::menu-button {
    border-left: 1px solid palette(dark);
    width: 14px;
}
QToolBar QToolButton[viewToggle="true"]::menu-arrow { width: 7px; height: 7px; }
QToolBar QToolButton[popupMode="1"] { padding-right: 18px; }
QToolBar QToolButton::menu-button {
    border-left: 1px solid palette(dark);
    width: 16px;
}
""")
