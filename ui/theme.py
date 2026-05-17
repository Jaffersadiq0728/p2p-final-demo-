"""
ui/theme.py — Cyberpunk dark theme matching HTML dashboard mockup.

Design language (from p2p_left_nav_dashboard.html):
  --bg:    #080810   app background
  --panel: #0c0c18   sidebar / header surface
  --card:  #111120   cards / elevated surfaces
  --cyan:  #00ffe0   primary accent
  --pink:  #ff00aa   secondary accent
  --yellow:#ffe600   warning
  --green: #00ff88   success / online
  --red:   #ff3355   danger
  --txt:   #dff7f4   primary text
  --muted: #4a6a68   dim text
  --bdr:   #1a1a30   border
"""

BG_APP          = "#080810"
BG_SIDEBAR      = "#0c0c18"
BG_CHAT_LIST    = "#0c0c18"
BG_CHAT         = "#080810"
BG_HEADER       = "#0c0c18"
BG_INPUT        = "#111120"
BG_CARD         = "#111120"
BG_HOVER        = "#141428"
BG_SELECTED     = "#001a15"

BG_BUBBLE_IN    = "#111120"
BG_BUBBLE_OUT   = "#001a15"
TEXT_BUBBLE_IN  = "#dff7f4"
TEXT_BUBBLE_OUT = "#00ffe0"

ACCENT          = "#00ffe0"
ACCENT2         = "#00ff88"
ACCENT3         = "#ff3355"
ACCENT4         = "#ffe600"
ACCENT5         = "#ff00aa"
ACCENT6         = "#00ffe0"

TEXT_PRI        = "#dff7f4"
TEXT_SEC        = "#7ab8b0"
TEXT_DIM        = "#4a6a68"

BORDER          = "#1a1a30"
BORDER_LIGHT    = "#1f1f38"

RADIUS_SM       = "6px"
RADIUS_MD       = "10px"
RADIUS_LG       = "14px"
RADIUS_XL       = "20px"
RADIUS_PILL     = "999px"

FONT_SYS  = '"SF Pro Display","Segoe UI Variable","Inter","Roboto","Helvetica Neue",sans-serif'
FONT_MONO = '"SF Mono","JetBrains Mono","Cascadia Code","Consolas",monospace'

NAV_WIDTH_COLLAPSED = 52
NAV_WIDTH_EXPANDED  = 52
CHAT_LIST_WIDTH     = 230

QSS = f"""
* {{
    font-family: {FONT_SYS};
    color: {TEXT_PRI};
    outline: none;
    border: none;
}}
QMainWindow, QDialog, QWidget {{ background: {BG_APP}; }}

QScrollBar:vertical {{ background: transparent; width: 2px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BORDER_LIGHT}; border-radius: 1px; min-height: 20px; }}
QScrollBar::handle:vertical:hover {{ background: {TEXT_DIM}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 2px; }}
QScrollBar::handle:horizontal {{ background: {BORDER_LIGHT}; border-radius: 1px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

QPushButton {{
    background: {BG_CARD};
    color: {TEXT_PRI};
    padding: 8px 16px;
    border-radius: {RADIUS_MD};
    font-size: 12px;
    font-weight: 500;
    border: 1px solid {BORDER};
}}
QPushButton:hover {{ background: {BG_HOVER}; border-color: {BORDER_LIGHT}; }}
QPushButton:pressed {{ background: {BG_APP}; }}
QPushButton:disabled {{ background: {BG_CARD}; color: {TEXT_DIM}; }}

QPushButton#btn_primary {{
    background: transparent;
    color: {ACCENT};
    border: 1px solid {ACCENT};
    font-weight: 600;
    padding: 8px 18px;
    border-radius: {RADIUS_PILL};
    font-size: 12px;
}}
QPushButton#btn_primary:hover {{ background: #001a15; }}

QPushButton#btn_success {{
    background: {ACCENT2};
    color: #001a15;
    font-weight: 700;
    padding: 10px 20px;
    border-radius: {RADIUS_PILL};
    font-size: 12px;
    border: none;
}}
QPushButton#btn_success:hover {{ background: #00cc6a; }}

QPushButton#btn_danger {{
    background: transparent;
    color: {ACCENT3};
    border: 1px solid {ACCENT3};
    font-weight: 600;
    padding: 8px 18px;
    border-radius: {RADIUS_PILL};
    font-size: 12px;
}}
QPushButton#btn_danger:hover {{ background: #200010; }}

QPushButton#btn_icon {{
    background: transparent;
    padding: 0;
    border-radius: 6px;
    border: 1px solid {BORDER};
    color: {TEXT_DIM};
}}
QPushButton#btn_icon:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}
QPushButton#btn_icon:checked {{ background: {BG_CARD}; border-color: {ACCENT}; color: {ACCENT}; }}

QPushButton#btn_send {{
    background: {ACCENT};
    color: #001a15;
    border-radius: 16px;
    font-size: 14px;
    font-weight: 700;
    border: none;
}}
QPushButton#btn_send:hover {{ background: #00ccb4; }}
QPushButton#btn_send:disabled {{ background: {BG_HOVER}; color: {TEXT_DIM}; }}

QPushButton#nav_item {{
    background: transparent;
    border-radius: 10px;
    border: none;
    padding: 10px;
    color: {TEXT_DIM};
    font-size: 13px;
}}
QPushButton#nav_item:hover {{ background: {BG_CARD}; color: {ACCENT}; }}
QPushButton#nav_item:checked {{ background: {BG_CARD}; color: {ACCENT}; }}

QLineEdit, QTextEdit, QPlainTextEdit {{
    background: {BG_APP};
    color: {TEXT_PRI};
    border: 1px solid {BORDER};
    border-radius: 20px;
    padding: 7px 14px;
    font-size: 12px;
    selection-background-color: {ACCENT};
    selection-color: #001a15;
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{
    border: 1px solid {ACCENT};
}}
QLineEdit:disabled {{ color: {TEXT_DIM}; }}

QComboBox {{
    background: {BG_INPUT};
    color: {TEXT_PRI};
    border-radius: {RADIUS_MD};
    border: 1px solid {BORDER};
    padding: 7px 12px;
    font-size: 12px;
}}
QComboBox:hover {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox::down-arrow {{
    image: none;
    border-left: 4px solid transparent;
    border-right: 4px solid transparent;
    border-top: 5px solid {TEXT_DIM};
    margin-right: 6px;
}}
QComboBox QAbstractItemView {{
    background: {BG_CARD};
    color: {TEXT_PRI};
    border: 1px solid {BORDER_LIGHT};
    border-radius: {RADIUS_MD};
    padding: 4px;
    selection-background-color: #001a15;
    selection-color: {ACCENT};
}}

QGroupBox {{
    background: {BG_CARD};
    border-radius: {RADIUS_LG};
    border: 1px solid {BORDER};
    margin-top: 16px;
    padding: 16px 18px 14px 18px;
    font-size: 11px;
    font-weight: 600;
    color: {TEXT_DIM};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 6px;
    left: 12px;
    color: {TEXT_DIM};
    font-size: 9px;
    letter-spacing: 2px;
}}

QListWidget {{
    background: {BG_CARD};
    border-radius: {RADIUS_LG};
    border: 1px solid {BORDER};
    padding: 4px;
    outline: none;
}}
QListWidget::item {{
    padding: 9px 10px;
    border-radius: {RADIUS_MD};
    color: {TEXT_PRI};
    margin: 1px 0;
    font-size: 12px;
}}
QListWidget::item:hover {{ background: {BG_HOVER}; }}
QListWidget::item:selected {{ background: #001a15; color: {ACCENT}; }}

QMenu {{
    background: {BG_CARD};
    border: 1px solid {BORDER_LIGHT};
    border-radius: {RADIUS_MD};
    padding: 4px;
}}
QMenu::item {{
    padding: 7px 16px;
    border-radius: 6px;
    color: {TEXT_PRI};
    font-size: 12px;
}}
QMenu::item:selected {{ background: #001a15; color: {ACCENT}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 3px 6px; }}

QToolTip {{
    background: {BG_CARD};
    color: {TEXT_PRI};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 11px;
}}

QSplitter::handle {{ background: {BORDER}; width: 1px; }}
QFrame {{ background: transparent; }}
QLabel {{ background: transparent; }}

QSpinBox {{
    background: {BG_INPUT};
    color: {TEXT_PRI};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_MD};
    padding: 7px 10px;
    font-size: 12px;
}}
QSpinBox::up-button, QSpinBox::down-button {{ width: 14px; background: transparent; }}
QSpinBox::up-arrow {{
    border-left: 3px solid transparent;
    border-right: 3px solid transparent;
    border-bottom: 4px solid {TEXT_DIM};
}}
QSpinBox::down-arrow {{
    border-left: 3px solid transparent;
    border-right: 3px solid transparent;
    border-top: 4px solid {TEXT_DIM};
}}
"""
