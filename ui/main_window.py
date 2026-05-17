"""
ui/main_window.py  — Cyberpunk edition
Layout mirrors p2p_left_nav_dashboard.html:
  [52px icon sidenav] | [230px chat list] | [main area]

Sidenav:
  Top    – avatar circle (click → profile/settings)
  Items  – Chats · Discover · Audit
  Sep    – hairline
  Pink   – incoming-request button with badge dot
  Spacer
  Bottom – Settings
"""
import asyncio, json, uuid, os
from datetime import datetime
from typing import Dict, Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QStackedWidget, QApplication, QSystemTrayIcon,
    QMenu, QFrame, QScrollArea, QSizePolicy, QFileDialog,
    QInputDialog, QMessageBox
)
from PyQt6.QtCore import Qt, QMetaObject, Q_ARG, pyqtSlot, QTimer, QSize, QPoint
from PyQt6.QtGui import (QPixmap, QPainter, QColor, QBrush, QPen,
                          QIcon, QFont, QLinearGradient)

from ui.theme import (
    QSS,
    BG_APP, BG_SIDEBAR, BG_CHAT_LIST, BG_HEADER,
    BG_CARD, BG_HOVER, BG_SELECTED,
    ACCENT, ACCENT2, ACCENT3, ACCENT4, ACCENT5, ACCENT6,
    TEXT_PRI, TEXT_SEC, TEXT_DIM,
    BORDER, BORDER_LIGHT,
    RADIUS_MD, RADIUS_LG,
    NAV_WIDTH_COLLAPSED, CHAT_LIST_WIDTH,
)
from ui.chat_list       import ChatListPanel
from ui.chat_view       import ChatView
from ui.radar_view      import RadarView
from ui.capsule_view    import CapsuleView
from ui.audit_view      import AuditView
from ui.settings_view   import SettingsView
from ui.bluetooth_view  import BluetoothView
from ui.approval_dialog import ApprovalDialog


AVATAR_COLORS = [
    ("#00ffe0", "#00ccb4"),
    ("#ff00aa", "#cc0088"),
    ("#ffe600", "#ccb800"),
    ("#00ff88", "#00cc6a"),
]


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_avatar_px(letter: str, size: int, c1: str, c2: str) -> QPixmap:
    px = QPixmap(size, size)
    px.fill(Qt.GlobalColor.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0, QColor(c1))
    grad.setColorAt(1, QColor(c2))
    p.setBrush(QBrush(grad))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(0, 0, size, size)
    p.setPen(QPen(QColor("#001a15")))
    f = QFont("SF Pro Display", int(size * 0.35), QFont.Weight.Bold)
    p.setFont(f)
    p.drawText(px.rect(), Qt.AlignmentFlag.AlignCenter, letter.upper())
    p.end()
    return px


def make_avatar(letter: str, color1: str, color2: str, size: int = 40) -> QPixmap:
    return _make_avatar_px(letter, size, color1, color2)


# ── Cyberpunk nav button ──────────────────────────────────────────────────────

class NavButton(QPushButton):
    """
    52×40 icon-only nav button styled exactly like the HTML .nb class:
      default  → transparent bg, muted icon
      hover    → card bg, cyan icon
      checked  → card bg, cyan icon, right-side 2px cyan bar
    """
    def __init__(self, icon_char: str, label: str, parent=None):
        super().__init__(parent)
        self._icon_char = icon_char
        self._label = label
        self.setCheckable(True)
        self.setObjectName("nav_item")
        self.setFixedSize(40, 40)
        self.setToolTip(label)
        self.setText(icon_char)
        self.setFont(QFont("Segoe UI Symbol", 14))

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.isChecked():
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(QColor(ACCENT)))
            # right-side 2px bar inset from right edge
            p.drawRoundedRect(self.width() - 2, 8, 2, self.height() - 16, 1, 1)
            p.end()


class NavBadge(QWidget):
    """Pink dot badge drawn over the request button."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(8, 8)
        self._visible = True

    def paintEvent(self, event):
        if not self._visible:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(QColor(ACCENT5)))
        p.drawEllipse(0, 0, 8, 8)
        p.end()


# ── Cyberpunk sidebar ─────────────────────────────────────────────────────────

class NavSidebar(QWidget):
    """
    52px icon-only sidebar matching HTML .sidenav:
      top    – avatar circle
      nav    – chats, discover, audit
      sep    – hairline
      pink   – request button + badge
      spacer
      bottom – settings
    """
    PINK_NAV_STYLE = f"""
        QPushButton#nav_item {{
            background: transparent;
            border-radius: 10px;
            border: none;
            padding: 10px;
            color: {TEXT_DIM};
        }}
        QPushButton#nav_item:hover {{ background: {BG_CARD}; color: {ACCENT5}; }}
        QPushButton#nav_item:checked {{ background: {BG_CARD}; color: {ACCENT5}; }}
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(52)
        self.setStyleSheet(
            f"background: {BG_SIDEBAR}; border-right: 1px solid {BORDER};"
        )
        self._btns: Dict[str, QPushButton] = {}
        self.on_nav = None  # callback(key)
        self._has_pending = True

        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 10, 6, 10)
        lay.setSpacing(2)
        lay.setAlignment(Qt.AlignmentFlag.AlignTop)

        # ── avatar ────────────────────────────────────────────────────────────
        self._avatar_btn = QPushButton("T")
        self._avatar_btn.setFixedSize(36, 36)
        self._avatar_btn.setFont(QFont("SF Pro Display", 13, QFont.Weight.Medium))
        self._avatar_btn.setStyleSheet(f"""
            QPushButton {{
                background: #001a15;
                border: 2px solid {ACCENT};
                border-radius: 18px;
                color: {ACCENT};
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{ border-color: white; }}
        """)
        self._avatar_btn.setToolTip("My Profile")
        self._avatar_btn.clicked.connect(lambda: self._nav("settings"))
        lay.addWidget(self._avatar_btn, alignment=Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(8)

        # ── main nav items ────────────────────────────────────────────────────
        _items = [
            ("chats",    "💬", "Chats"),
            ("radar",    "📡", "Discover peers"),
            ("audit",    "📋", "Audit log"),
        ]
        for key, icon, label in _items:
            btn = NavButton(icon, label)
            btn.clicked.connect(lambda _, k=key: self._nav(k))
            self._btns[key] = btn
            lay.addWidget(btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        # ── separator ─────────────────────────────────────────────────────────
        sep = QFrame()
        sep.setFixedSize(24, 1)
        sep.setStyleSheet(f"background: {BORDER};")
        lay.addWidget(sep, alignment=Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(2)

        # ── request button + badge ────────────────────────────────────────────
        req_wrap = QWidget()
        req_wrap.setFixedSize(40, 40)
        req_wrap.setStyleSheet("background: transparent;")
        self._req_btn = QPushButton("👤", req_wrap)
        self._req_btn.setFixedSize(40, 40)
        self._req_btn.setFont(QFont("Segoe UI Symbol", 14))
        self._req_btn.setObjectName("nav_item")
        self._req_btn.setToolTip("Incoming requests")
        self._req_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border-radius: 10px;
                border: none;
                color: {TEXT_DIM};
            }}
            QPushButton:hover {{ background: {BG_CARD}; color: {ACCENT5}; }}
        """)
        self._req_btn.clicked.connect(lambda: self._nav("requests"))
        self._badge = NavBadge(req_wrap)
        self._badge.move(26, 6)
        lay.addWidget(req_wrap, alignment=Qt.AlignmentFlag.AlignHCenter)

        lay.addStretch()

        # ── settings at bottom ────────────────────────────────────────────────
        settings_btn = NavButton("⚙", "Settings")
        settings_btn.clicked.connect(lambda: self._nav("settings"))
        self._btns["settings"] = settings_btn
        lay.addWidget(settings_btn, alignment=Qt.AlignmentFlag.AlignHCenter)

        # default active
        self._btns["chats"].setChecked(True)

    def set_active(self, key: str):
        for k, btn in self._btns.items():
            btn.setChecked(k == key)

    def set_avatar(self, letter: str, c1: str, c2: str):
        px = _make_avatar_px(letter, 36, c1, c2)
        self._avatar_btn.setIcon(QIcon(px))
        self._avatar_btn.setIconSize(QSize(36, 36))
        self._avatar_btn.setText("")

    def set_online(self, online: bool):
        # could update a status dot here if desired
        pass

    def set_badge(self, visible: bool):
        self._has_pending = visible
        self._badge._visible = visible
        self._badge.update()

    def _nav(self, key: str):
        if key != "requests":
            self.set_active(key)
        if self.on_nav:
            self.on_nav(key)


# ── Main window ───────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self, app, loop, node, db, identity):
        super().__init__()
        self._app      = app
        self._loop     = loop
        self._node     = node
        self._db       = db
        self._identity = identity
        self._chats: Dict[str, ChatView] = {}
        self._active_peer: Optional[str] = None
        self._pending_requests: Dict[str, dict] = {}
        self._user_name = identity.name
        self._user_avatar_color = AVATAR_COLORS[0]

        self._setup_window()
        self._setup_ui()
        self._setup_tray()
        self._wire_callbacks()
        self._load_initial()

        self._topo_timer = QTimer(self)
        self._topo_timer.timeout.connect(self._refresh)
        self._topo_timer.start(3000)

    # ── Window ────────────────────────────────────────────────────────────────
    def _setup_window(self):
        self.setWindowTitle("P2P Secure Messenger")
        self.resize(1100, 720)
        self.setMinimumSize(860, 560)
        self.setStyleSheet(QSS)

    # ── UI ────────────────────────────────────────────────────────────────────
    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── sidenav ───────────────────────────────────────────────────────────
        self._nav = NavSidebar()
        self._nav.on_nav = self._on_nav
        root.addWidget(self._nav)

        # ── chat list column ──────────────────────────────────────────────────
        self._chat_list = ChatListPanel(self._db, self._identity)
        self._chat_list.setFixedWidth(CHAT_LIST_WIDTH)
        self._chat_list.peer_selected.connect(self._open_chat)
        self._chat_list.connect_requested.connect(self._initiate_connect)
        self._chat_list.approve_requested.connect(self._on_approve)
        self._chat_list.reject_requested.connect(self._on_reject)
        # Style the chat list column
        self._chat_list.setStyleSheet(
            f"background: {BG_CHAT_LIST}; border-right: 1px solid {BORDER};"
        )
        root.addWidget(self._chat_list)

        # ── main stacked area ─────────────────────────────────────────────────
        self._stack = QStackedWidget()
        self._stack.setStyleSheet(f"background: {BG_APP};")
        root.addWidget(self._stack, stretch=1)

        self._welcome_page = self._make_welcome()
        self._stack.addWidget(self._welcome_page)   # 0

        self._chat_page = QWidget()
        self._chat_page.setStyleSheet(f"background:{BG_APP};")
        self._chat_page_layout = QVBoxLayout(self._chat_page)
        self._chat_page_layout.setContentsMargins(0, 0, 0, 0)
        self._stack.addWidget(self._chat_page)       # 1

        self._radar = RadarView()
        self._radar.peer_selected.connect(self._open_chat)
        self._radar.manual_connect_requested.connect(self._manual_connect)
        self._stack.addWidget(self._radar)            # 2

        self._capsule = CapsuleView(self._db)
        self._stack.addWidget(self._capsule)          # 3

        self._bluetooth = BluetoothView(self._loop, node=self._node)
        self._stack.addWidget(self._bluetooth)        # 4

        self._audit = AuditView(self._db)
        self._stack.addWidget(self._audit)            # 5

        self._settings = SettingsView(self._identity, self._db)
        self._settings.name_changed.connect(self._on_name_changed)
        self._settings.avatar_changed.connect(self._on_avatar_changed)
        self._stack.addWidget(self._settings)         # 6

        self._stack.setCurrentIndex(0)

    def _make_welcome(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet(f"background: {BG_APP};")
        lay = QVBoxLayout(w)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.setSpacing(16)

        # Big cyan lock emoji as icon
        ico = QLabel("🔒")
        ico.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ico.setStyleSheet(f"font-size: 56px; color: {ACCENT};")

        title = QLabel("Select a chat to start messaging")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"color: {TEXT_PRI}; font-size: 16px; font-weight: 600;")

        sub = QLabel("End-to-end encrypted · ECDH P-256 · AES-256-GCM")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(
            f"color: {TEXT_DIM}; font-size: 11px; letter-spacing: 1px;"
        )

        # ECDH tag pill  (matches HTML .enc-tag)
        tag = QLabel("⚿ ECDH")
        tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tag.setFixedHeight(22)
        tag.setStyleSheet(f"""
            color: {ACCENT};
            background: #001a15;
            border: 1px solid {ACCENT};
            border-radius: 11px;
            font-size: 10px;
            letter-spacing: 1px;
            padding: 2px 12px;
        """)

        lay.addWidget(ico)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addSpacing(8)
        lay.addWidget(tag, alignment=Qt.AlignmentFlag.AlignCenter)
        return w

    # ── Nav routing ───────────────────────────────────────────────────────────
    def _on_nav(self, key: str):
        page_map = {
            "chats":    0,
            "radar":    2,
            "capsule":  3,
            "bluetooth":4,
            "audit":    5,
            "settings": 6,
            "profile":  6,
        }
        show_list = key in ("chats",)
        self._chat_list.setVisible(show_list)

        if key == "requests":
            # show chat list which shows pending requests
            self._chat_list.setVisible(True)
            self._stack.setCurrentIndex(0)
            self._nav.set_active("chats")
            return

        idx = page_map.get(key, 0)
        if key == "chats" and self._active_peer is None:
            idx = 0
        elif key == "chats" and self._active_peer:
            idx = 1
        self._stack.setCurrentIndex(idx)

    # ── Callbacks ─────────────────────────────────────────────────────────────
    def _wire_callbacks(self):
        def _q(slot):
            def cb(*args):
                data = json.dumps(list(args), default=str)
                QMetaObject.invokeMethod(
                    self, slot,
                    Qt.ConnectionType.QueuedConnection, Q_ARG(str, data)
                )
            return cb
        self._node.on_peer_discovered    = _q("_s_discovered")
        self._node.on_peer_connected     = _q("_s_connected")
        self._node.on_peer_disconnected  = _q("_s_disconnected")
        self._node.on_message_received   = _q("_s_message")
        self._node.on_connection_request = _q("_s_conn_request")
        self._node.on_self_destruct      = _q("_s_self_destruct")

    @pyqtSlot(str)
    def _s_self_destruct(self, data):
        args = json.loads(data)
        pid = args[0] if args else ""
        mid = args[1] if len(args) > 1 else ""
        if pid in self._chats:
            self._chats[pid].remove_message(mid)
            self._chats[pid].add_system("💣 A self-destructing message was removed")
        self._audit.add_event("self_destruct", pid, f"mid={mid[:8]}")

    @pyqtSlot(str)
    def _s_discovered(self, data):
        args = json.loads(data); info = args[0]
        pid = info.get("peer_id", ""); name = info.get("name", "Unknown")
        row = self._db.get_peer(pid)
        status = row["status"] if row else "discovered"
        self._radar.add_peer(pid, name, status)
        self._chat_list.refresh_peers()
        self._nav.set_online(True)
        self._audit.add_event("discovered", pid, f"ip={info.get('ip')}")

    @pyqtSlot(str)
    def _s_connected(self, data):
        args = json.loads(data); pid = args[0]
        peer = self._db.get_peer(pid); name = peer["name"] if peer else pid[:8]
        self._radar.update_status(pid, "trusted")
        self._radar.set_connected(self._node.get_connected_peers())
        self._chat_list.refresh_peers()
        self._chat_list.set_peer_online(pid, True)
        if pid in self._chats:
            self._chats[pid].set_online(True)
            self._chats[pid].add_system("⚡ Connected · ECDH session established · Syncing…")
        self._audit.add_event("connected", pid)
        self._notify("Connected", f"Now chatting securely with {name}")
        self._update_status()

    @pyqtSlot(str)
    def _s_disconnected(self, data):
        args = json.loads(data); pid = args[0]
        self._chat_list.set_peer_online(pid, False)
        self._radar.set_connected(self._node.get_connected_peers())
        if pid in self._chats:
            self._chats[pid].set_online(False)
            self._chats[pid].add_system("🔴 Peer offline — messages queued for reconnect")
        self._audit.add_event("disconnected", pid)
        self._update_status()

    @pyqtSlot(str)
    def _s_message(self, data):
        args = json.loads(data); msg = args[0]

        if msg.get("type") == "sync_complete":
            pid = msg.get("peer_id")
            if pid and pid in self._chats:
                self._reload_chat(pid)
                self._chats[pid].add_system(f"⟳ Synced {msg.get('count','?')} messages")
            return

        if msg.get("type") == "is_typing":
            pid = msg.get("peer_id") or msg.get("sender_id")
            if pid and pid in self._chats: self._chats[pid].show_typing(True)
            self._chat_list.set_typing(pid, True)
            return
        if msg.get("type") == "stopped_typing":
            pid = msg.get("peer_id") or msg.get("sender_id")
            if pid and pid in self._chats: self._chats[pid].show_typing(False)
            self._chat_list.set_typing(pid, False)
            return
        if msg.get("type") == "read_receipt":
            mid = msg.get("message_id"); pid = msg.get("sender_id")
            if pid and pid in self._chats:
                self._chats[pid].update_receipt(mid, msg.get("status", "delivered"))
            return

        if msg.get("type") == "file_progress":
            pid = msg.get("peer_id")
            if pid in self._chats:
                self._chats[pid].update_file_progress(
                    msg.get("message_id", ""), msg.get("progress", 0))
            return

        if msg.get("type") == "file_complete":
            pid = msg.get("peer_id")
            msg["direction"] = "received"
            msg["msg_type"]  = "image" if msg.get("is_image") else "file_offer"
            msg["content"]   = msg.get("filename", "file")
            if pid in self._chats:
                self._chats[pid].add_message(msg)
                self._chat_list.update_last_msg(
                    pid,
                    ("📷 " if msg["msg_type"] == "image" else "📎 ") + msg.get("filename", ""),
                    msg.get("timestamp", ""),
                )
            else:
                self._chat_list.set_unread(pid)
                self._chat_list.update_last_msg(
                    pid,
                    ("📷 " if msg["msg_type"] == "image" else "📎 ") + msg.get("filename", ""),
                    msg.get("timestamp", ""),
                )
                self._notify("File received", f"{msg.get('filename','file')} from peer")
            return

        if msg.get("type") == "profile_update":
            pid = msg.get("peer_id"); name = msg.get("name", "")
            if name:
                self._chat_list.refresh_peers()
                if pid in self._chats:
                    self._chats[pid].peer_name = name
                    self._chats[pid].add_system(f"Peer renamed to {name}")
            return

        pid = msg.get("peer_id")
        if pid:
            self._chat_list.update_last_msg(pid, msg.get("content", ""), msg.get("timestamp", ""))
        if pid in self._chats:
            self._chats[pid].add_message(msg)
        else:
            self._chat_list.set_unread(pid)
            self._notify("New Message",
                         f"{msg.get('sender_id','?')[:8]}: {str(msg.get('content',''))[:60]}")

    @pyqtSlot(str)
    def _s_conn_request(self, data):
        args = json.loads(data); peer_info = args[0]
        pid  = peer_info.get("peer_id", "")
        name = peer_info.get("name", "Unknown")
        self._pending_requests[pid] = peer_info
        self._chat_list.add_pending_request(peer_info)
        self._radar.add_peer(pid, name, "pending")
        self._audit.add_event("conn_request", pid)
        self._notify("⚡ Connection Request", f"{name} wants to connect")
        self._nav.set_badge(True)
        self._chat_list.setVisible(True)
        self._stack.setCurrentIndex(0)
        self._nav.set_active("chats")
        self.show()
        self.raise_()
        self.activateWindow()

    # ── Actions ───────────────────────────────────────────────────────────────
    def _open_chat(self, peer_id: str):
        peer = self._db.get_peer(peer_id)
        name = peer["name"] if peer else peer_id[:8]
        self._active_peer = peer_id

        if peer_id not in self._chats:
            chat = ChatView(peer_id, name,
                            my_id=self._identity.device_id,
                            node=self._node,
                            loop=self._loop,
                            db=self._db)
            chat.send_requested.connect(self._handle_send)
            chat.file_requested.connect(self._handle_file)
            chat.typing_started.connect(self._handle_typing_start)
            chat.typing_stopped.connect(self._handle_typing_stop)
            chat.react_requested.connect(self._handle_react)
            self._chats[peer_id] = chat

        while self._chat_page_layout.count():
            item = self._chat_page_layout.takeAt(0)
            if item.widget(): item.widget().setParent(None)
        self._chat_page_layout.addWidget(self._chats[peer_id])

        connected = self._node.is_connected(peer_id)
        self._chats[peer_id].set_online(connected)
        self._reload_chat(peer_id)
        self._chat_list.set_active(peer_id)
        self._chat_list.clear_unread(peer_id)
        self._stack.setCurrentIndex(1)
        self._nav.set_active("chats")

    def _reload_chat(self, peer_id: str):
        if peer_id not in self._chats: return
        rows = self._db.get_messages_for_peer(peer_id)
        self._chats[peer_id].load_messages(
            rows, decrypt_fn=self._node.decrypt_message_content)

    def _initiate_connect(self, peer_id: str, ip: str, port: int):
        asyncio.run_coroutine_threadsafe(
            self._node.connect_to_peer(ip, port), self._loop)
        self._audit.add_event("conn_initiated", peer_id, f"ip={ip}:{port}")

    def _on_approve(self, peer_id: str):
        self._pending_requests.pop(peer_id, None)
        asyncio.run_coroutine_threadsafe(
            self._node.approve_connection(peer_id), self._loop)
        self._audit.add_event("conn_approved", peer_id)
        if not self._pending_requests:
            self._nav.set_badge(False)
        QTimer.singleShot(600, self._chat_list.refresh_peers)

    def _on_reject(self, peer_id: str):
        self._pending_requests.pop(peer_id, None)
        asyncio.run_coroutine_threadsafe(
            self._node.reject_connection(peer_id), self._loop)
        self._audit.add_event("conn_rejected", peer_id)
        if not self._pending_requests:
            self._nav.set_badge(False)
        QTimer.singleShot(600, self._chat_list.refresh_peers)

    def _manual_connect(self, ip: str, port: int):
        self._audit.add_event("manual_connect", "", f"target={ip}:{port}")
        async def _go():
            try:
                await self._node.connect_to_peer(ip, port)
            except Exception as e:
                QMetaObject.invokeMethod(
                    self, "_show_manual_error",
                    Qt.ConnectionType.QueuedConnection,
                    Q_ARG(str, f"{ip}:{port} → {e}"),
                )
        asyncio.run_coroutine_threadsafe(_go(), self._loop)

    @pyqtSlot(str)
    def _show_manual_error(self, msg: str):
        QMessageBox.warning(
            self, "Connect failed",
            f"Could not reach peer:\n\n{msg}\n\n"
            "Possible causes:\n"
            "• Firewall blocking TCP 47778\n"
            "• Peer not running the app\n"
            "• Different subnets\n"
            "• Wrong IP address",
        )
        self._audit.add_event("manual_connect_failed", "", msg)

    def _handle_send(self, peer_id: str, content: str,
                     ttl_seconds: int = 0, reply_to_id: str = ""):
        mid = str(uuid.uuid4()); ts = datetime.utcnow().isoformat()
        msg = {
            "message_id": mid, "sender_id": self._identity.device_id,
            "peer_id": peer_id, "timestamp": ts, "content": content,
            "direction": "sent", "verified": True, "signed": True, "msg_type": "text",
        }
        if ttl_seconds > 0: msg["ttl_seconds"] = ttl_seconds
        if reply_to_id:     msg["reply_to"] = reply_to_id
        if peer_id in self._chats: self._chats[peer_id].add_message(msg)
        self._chat_list.update_last_msg(peer_id, content, ts)
        asyncio.run_coroutine_threadsafe(
            self._node.send_message(peer_id, content, ttl_seconds=ttl_seconds),
            self._loop)

    def _handle_react(self, peer_id: str, message_id: str, emoji: str):
        asyncio.run_coroutine_threadsafe(
            self._node.send_reaction(peer_id, message_id, emoji), self._loop)

    def _handle_file(self, peer_id: str, file_path: str):
        if not self._node.is_connected(peer_id):
            if peer_id in self._chats:
                self._chats[peer_id].add_system("⚠ Must be connected to send files")
            return
        import mimetypes
        if not os.path.exists(file_path): return
        fname = os.path.basename(file_path)
        fsize = os.path.getsize(file_path)
        mtype, _ = mimetypes.guess_type(file_path)
        is_image = bool(mtype and mtype.startswith("image/"))
        mid = str(uuid.uuid4()); ts = datetime.utcnow().isoformat()
        msg = {
            "message_id": mid, "sender_id": self._identity.device_id,
            "peer_id": peer_id, "timestamp": ts, "content": fname,
            "direction": "sent", "msg_type": "image" if is_image else "file_offer",
            "filename": fname, "size": fsize, "local_path": file_path, "progress": 0,
        }
        if peer_id in self._chats: self._chats[peer_id].add_message(msg)
        asyncio.run_coroutine_threadsafe(
            self._node.send_file(peer_id, file_path, is_image=is_image), self._loop)

    def _handle_typing_start(self, peer_id: str):
        asyncio.run_coroutine_threadsafe(
            self._node.send_typing(peer_id, True), self._loop)

    def _handle_typing_stop(self, peer_id: str):
        asyncio.run_coroutine_threadsafe(
            self._node.send_typing(peer_id, False), self._loop)

    def _on_name_changed(self, name: str):
        self._user_name = name
        asyncio.run_coroutine_threadsafe(
            self._node.broadcast_profile_update(
                name, {"colors": getattr(self, "_user_avatar_color", None)}),
            self._loop)
        self._audit.add_event("profile_changed", "", f"name={name}")

    def _on_avatar_changed(self, colors):
        self._user_avatar_color = colors
        self._nav.set_avatar(self._user_name[0], colors[0], colors[1])
        asyncio.run_coroutine_threadsafe(
            self._node.broadcast_profile_update(
                self._user_name, {"colors": colors}),
            self._loop)

    # ── Tray ──────────────────────────────────────────────────────────────────
    def _setup_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable(): return
        self._tray = QSystemTrayIcon(self)
        self._tray.setToolTip("P2P Secure Messenger")
        menu = QMenu()
        menu.addAction("Show", self.show)
        menu.addAction("Hide", self.hide)
        menu.addSeparator()
        menu.addAction("Quit", self._app.quit)
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(
            lambda r: (self.show(), self.raise_()) if
            r == QSystemTrayIcon.ActivationReason.Trigger and not self.isVisible()
            else self.hide()
        )
        self._tray.show()

    def _notify(self, title: str, msg: str):
        if hasattr(self, "_tray"):
            self._tray.showMessage(title, msg,
                QSystemTrayIcon.MessageIcon.Information, 3000)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _load_initial(self):
        peers = self._db.get_all_peers()
        for p in peers:
            self._radar.add_peer(p["peer_id"], p["name"], p["status"])
        self._chat_list.refresh_peers()
        self._update_status()
        name = self._identity.name
        if name:
            self._avatar_letter = name[0].upper()
            self._nav._avatar_btn.setText(self._avatar_letter)
            c1, c2 = AVATAR_COLORS[0]
            self._nav.set_avatar(self._avatar_letter, c1, c2)

    def _refresh(self):
        connected = self._node.get_connected_peers()
        self._radar.set_connected(connected)
        self._chat_list.refresh_peers()
        self._update_status()

    def _update_status(self):
        connected = self._node.get_connected_peers()
        self._nav.set_online(len(connected) > 0)

    def closeEvent(self, event):
        self._topo_timer.stop()
        if hasattr(self, "_tray"): self._tray.hide()
        super().closeEvent(event)
