"""Polished, keyboard-friendly seven-screen eSim tool manager interface."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtGui import QColor, QFont, QIcon, QDesktopServices
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QProgressBar, QPushButton,
    QScrollArea, QSizePolicy, QStackedWidget, QStyle, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

from app.core.configuration_manager import ConfigurationManager
from app.core.dependency_checker import DependencyChecker
from app.core.environment_manager import EnvironmentManager
from app.core.installation_manager import InstallationManager, adapter_for
from app.core.logging_manager import ActivityLog
from app.core.tool_detector import ToolDetector, valid_executable
from app.core.tool_registry import TOOLS
from app.core.update_manager import UpdateManager
from app.platforms import current_platform
from app.workers.background_worker import BackgroundWorker


THEMES = {
    "dark": """
        QWidget { background:#111827; color:#e5e7eb; font-family:'Segoe UI'; font-size:10pt; }
        QLabel { background:transparent; border:0; }
        QMainWindow, QScrollArea, QScrollArea > QWidget > QWidget { background:#111827; }
        QListWidget { background:#0b1220; border:0; padding:12px 8px; outline:0; }
        QListWidget::item { padding:12px 10px; margin:3px 2px; border-radius:7px; color:#aebbd0; }
        QListWidget::item:selected { background:#1e3a5f; color:#eff6ff; border-left:3px solid #60a5fa; }
        QFrame#Card { background:#182234; border:1px solid #29384d; border-radius:12px; }
        QLabel#Title { font-size:21pt; font-weight:650; color:#f8fafc; }
        QLabel#Subtitle { color:#9aabc1; }
        QLabel#Metric { font-size:23pt; font-weight:650; color:#f8fafc; }
        QPushButton { background:#243349; border:1px solid #354761; border-radius:7px; padding:8px 13px; color:#eaf2ff; }
        QPushButton:hover { background:#30445f; border-color:#60a5fa; }
        QPushButton:pressed { background:#1d2b3e; }
        QPushButton:disabled { color:#718096; background:#1a2432; }
        QPushButton#Primary { background:#2563eb; border-color:#3b82f6; color:white; font-weight:600; }
        QPushButton#Primary:hover { background:#1d4ed8; }
        QPushButton#Primary:disabled { color:#718096; background:#1a2432; border-color:#29384d; font-weight:400; }
        QLineEdit, QComboBox, QTextEdit, QTableWidget { background:#0f1724; border:1px solid #344258; border-radius:6px; padding:6px; selection-background-color:#2563eb; }
        QHeaderView::section { background:#202d40; color:#bfcee1; padding:8px; border:0; border-bottom:1px solid #3a4960; font-weight:600; }
        QTableWidget { gridline-color:#29384d; alternate-background-color:#151f2e; }
        QProgressBar { background:#202d40; border:0; border-radius:4px; height:8px; text-align:center; }
        QProgressBar::chunk { background:#3b82f6; border-radius:4px; }
        QStatusBar { background:#0b1220; color:#aebbd0; border-top:1px solid #29384d; }
        QComboBox QAbstractItemView { background:#182234; selection-background-color:#2563eb; }
    """,
    "light": """
        QWidget { background:#f3f6fb; color:#1e293b; font-family:'Segoe UI'; font-size:10pt; }
        QLabel { background:transparent; border:0; }
        QMainWindow, QScrollArea, QScrollArea > QWidget > QWidget { background:#f3f6fb; }
        QListWidget { background:#e8eef7; border:0; padding:12px 8px; outline:0; }
        QListWidget::item { padding:12px 10px; margin:3px 2px; border-radius:7px; color:#475569; }
        QListWidget::item:selected { background:#dbeafe; color:#1d4ed8; border-left:3px solid #2563eb; }
        QFrame#Card { background:#ffffff; border:1px solid #d6deea; border-radius:12px; }
        QLabel#Title { font-size:21pt; font-weight:650; color:#0f172a; }
        QLabel#Subtitle { color:#64748b; }
        QLabel#Metric { font-size:23pt; font-weight:650; color:#0f172a; }
        QPushButton { background:#ffffff; border:1px solid #cbd5e1; border-radius:7px; padding:8px 13px; color:#1e293b; }
        QPushButton:hover { background:#eff6ff; border-color:#60a5fa; }
        QPushButton:pressed { background:#dbeafe; }
        QPushButton:disabled { color:#94a3b8; background:#f1f5f9; }
        QPushButton#Primary { background:#2563eb; border-color:#2563eb; color:white; font-weight:600; }
        QPushButton#Primary:hover { background:#1d4ed8; }
        QPushButton#Primary:disabled { color:#94a3b8; background:#e2e8f0; border-color:#cbd5e1; font-weight:400; }
        QLineEdit, QComboBox, QTextEdit, QTableWidget { background:#ffffff; border:1px solid #cbd5e1; border-radius:6px; padding:6px; selection-background-color:#2563eb; }
        QHeaderView::section { background:#e8eef7; color:#334155; padding:8px; border:0; border-bottom:1px solid #cbd5e1; font-weight:600; }
        QTableWidget { gridline-color:#e2e8f0; alternate-background-color:#f8fafc; }
        QProgressBar { background:#dbe4f0; border:0; border-radius:4px; height:8px; text-align:center; }
        QProgressBar::chunk { background:#2563eb; border-radius:4px; }
        QStatusBar { background:#e8eef7; color:#475569; border-top:1px solid #cbd5e1; }
    """,
}


class MainWindow(QMainWindow):
    NAV_ITEMS = ["Dashboard", "Manage Tools", "Dependency Checker", "Update Manager", "Settings", "Activity Logs", "About"]
    NAV_ICONS = [
        QStyle.StandardPixmap.SP_ComputerIcon, QStyle.StandardPixmap.SP_DriveHDIcon,
        QStyle.StandardPixmap.SP_DialogApplyButton, QStyle.StandardPixmap.SP_BrowserReload,
        QStyle.StandardPixmap.SP_FileDialogDetailedView, QStyle.StandardPixmap.SP_FileIcon,
        QStyle.StandardPixmap.SP_MessageBoxInformation,
    ]

    def __init__(self):
        super().__init__()
        self.setWindowTitle("eSim Automated Tool Manager")
        self.setWindowIcon(QIcon(self._icon_path()))
        self.resize(1180, 780)
        self.setMinimumSize(900, 620)
        self.setFont(QFont("Segoe UI", 10))
        self.config = ConfigurationManager()
        try:
            self.config.load()
        except Exception as exc:
            QMessageBox.warning(self, "Settings could not be loaded", str(exc))
        self._apply_saved_application_path()
        self.activity = ActivityLog()
        self.activity.logger.setLevel(self.config.data.get("logging", {}).get("level", "INFO"))
        self.detector = ToolDetector(self.config.data.get("paths", {}))
        self.checker = DependencyChecker(self.detector)
        self.installer = InstallationManager(self.detector, self.activity)
        self.updates = UpdateManager(self.detector)
        self.environment = EnvironmentManager()
        self.pool = QThreadPool.globalInstance()
        self.scans = []
        self.update_results: dict[str, dict] = {}
        self._active_worker = None
        self._busy_controls: list[QPushButton] = []
        self.tool_action_buttons: dict[str, QPushButton] = {}
        self.update_action_button: QPushButton | None = None
        self.selected_tool_label: QLabel | None = None
        self.last_scan_at: str | None = None
        self._build_shell()
        self._build_dashboard()
        self._build_tools()
        self._build_dependencies()
        self._build_updates()
        self._build_settings()
        self._build_logs()
        self._build_about()
        self._update_tool_actions()
        self.apply_theme(self.config.data.get("theme", "dark"))
        self.refresh()

    @staticmethod
    def _icon_path() -> str:
        root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
        return str(root / "assets" / "eSimToolManager.png")

    def _apply_saved_application_path(self) -> None:
        entries = []
        for raw in self.config.data.get("application_path_entries", []):
            path = Path(os.path.expandvars(os.path.expanduser(str(raw))))
            if path.is_dir():
                entries.append(str(path.resolve()))
        current = os.environ.get("PATH", "")
        normalized = {os.path.normcase(os.path.normpath(p)) for p in current.split(os.pathsep) if p}
        additions = [p for p in entries if os.path.normcase(os.path.normpath(p)) not in normalized]
        if additions:
            os.environ["PATH"] = os.pathsep.join([*additions, current]).strip(os.pathsep)

    def _build_shell(self) -> None:
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.setCentralWidget(root)
        self.nav = QListWidget()
        self.nav.setAccessibleName("Application navigation")
        self.nav.setFixedWidth(205)
        for icon, name in zip(self.NAV_ICONS, self.NAV_ITEMS):
            item = QListWidgetItem(name)
            item.setIcon(self.style().standardIcon(icon))
            item.setData(Qt.ItemDataRole.UserRole, name)
            item.setData(Qt.ItemDataRole.AccessibleTextRole, name)
            self.nav.addItem(item)
        root_layout.addWidget(self.nav)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(22, 18, 22, 12)
        content_layout.setSpacing(12)
        self.pages = QStackedWidget()
        self.page_widgets: dict[str, QWidget] = {}
        for name in self.NAV_ITEMS:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            page = QWidget()
            page.setLayout(QVBoxLayout())
            page.layout().setContentsMargins(2, 2, 10, 8)
            page.layout().setSpacing(14)
            scroll.setWidget(page)
            self.page_widgets[name] = page
            self.pages.addWidget(scroll)
        content_layout.addWidget(self.pages, 1)
        status = QHBoxLayout()
        self.busy_label = QLabel("Ready")
        self.busy_label.setAccessibleName("Operation status")
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedWidth(150)
        self.progress.hide()
        status.addWidget(self.busy_label, 1)
        status.addWidget(self.progress)
        content_layout.addLayout(status)
        root_layout.addWidget(content, 1)
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.nav.currentRowChanged.connect(self._update_tool_actions)
        self.nav.setCurrentRow(0)

    def _heading(self, name: str, title: str, subtitle: str) -> None:
        page = self.page_widgets[name]
        heading = QLabel(title)
        heading.setObjectName("Title")
        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("Subtitle")
        subtitle_label.setWordWrap(True)
        page.layout().addWidget(heading)
        page.layout().addWidget(subtitle_label)

    @staticmethod
    def _card(parent: QWidget, title: str | None = None) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame(parent)
        card.setObjectName("Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        if title:
            label = QLabel(title)
            label.setStyleSheet("font-weight:600; font-size:12pt; background:transparent; border:0;")
            layout.addWidget(label)
        return card, layout

    def _button(self, parent: QWidget, label: str, callback, *, primary: bool = False) -> QPushButton:
        button = QPushButton(label)
        button.setMinimumHeight(36)
        button.setAccessibleName(label)
        if primary:
            button.setObjectName("Primary")
        button.clicked.connect(callback)
        self._busy_controls.append(button)
        return button

    def _build_dashboard(self) -> None:
        page = self.page_widgets["Dashboard"]
        self._heading("Dashboard", "Environment overview", "Inspect eSim's external EDA dependencies and take safe, user-confirmed actions.")
        cards_row = QHBoxLayout()
        self.metric_labels = {}
        self.metric_icon_labels = {}
        metric_icons = {
            "verified": QStyle.StandardPixmap.SP_MessageBoxQuestion,
            "missing": QStyle.StandardPixmap.SP_MessageBoxInformation,
            "attention": QStyle.StandardPixmap.SP_MessageBoxInformation,
        }
        for key, title in (("verified", "Verified tools"), ("missing", "Missing tools"), ("attention", "Needs attention")):
            card, layout = self._card(page)
            heading = QHBoxLayout()
            icon = QLabel()
            icon.setPixmap(self.style().standardIcon(metric_icons[key]).pixmap(20, 20))
            icon.setAccessibleName(f"{title} status icon")
            heading.addWidget(icon)
            self.metric_icon_labels[key] = icon
            title_label = QLabel(title)
            title_label.setStyleSheet("font-weight:600; font-size:12pt; background:transparent; border:0;")
            heading.addWidget(title_label)
            heading.addStretch(1)
            layout.addLayout(heading)
            metric = QLabel("—")
            metric.setObjectName("Metric")
            metric.setAccessibleName(title)
            detail = QLabel("Waiting for the first scan")
            detail.setObjectName("Subtitle")
            detail.setWordWrap(True)
            layout.addWidget(metric)
            layout.addWidget(detail)
            self.metric_labels[key] = (metric, detail)
            cards_row.addWidget(card, 1)
        page.layout().addLayout(cards_row)
        self.tool_status_row = QHBoxLayout()
        page.layout().addLayout(self.tool_status_row)
        actions_card, actions = self._card(page, "Quick actions")
        row = QGridLayout()
        for index, (text, fn, primary) in enumerate([
            ("Scan dependencies", self.scan_all, True), ("Manage tools", lambda: self.navigate("Manage Tools"), False),
            ("Check updates", self.refresh_updates, False), ("View activity", lambda: self.navigate("Activity Logs"), False),
            ("Settings", lambda: self.navigate("Settings"), False),
        ]):
            # Two columns keep the actions readable on compact laptop widths.
            button = self._button(actions_card, text, fn, primary=primary)
            row.addWidget(button, index // 2, index % 2)
        actions.addLayout(row)
        page.layout().addWidget(actions_card)
        recent, recent_layout = self._card(page, "Recent activity")
        self.dashboard_activity = QLabel("No recent activity yet")
        self.dashboard_activity.setWordWrap(True)
        recent_layout.addWidget(self.dashboard_activity)
        page.layout().addWidget(recent)
        page.layout().addStretch(1)

    def _build_tools(self) -> None:
        page = self.page_widgets["Manage Tools"]
        self._heading("Manage Tools", "Manage tools", "Detection is read-only. Install and update actions show the exact operation and require confirmation.")
        card, layout = self._card(page, "Supported tools")
        self.tool_table = QTableWidget(0, 5)
        self.tool_table.setHorizontalHeaderLabels(["Tool", "Version", "Status", "Executable path", "Update"])
        self._prepare_table(self.tool_table)
        for column, width in enumerate((90, 70, 125, 160, 100)):
            self.tool_table.setColumnWidth(column, width)
        self.tool_table.setToolTip("Select a row to enable tool actions. Use View details to read a complete executable path.")
        self.tool_empty_state = QLabel("Scanning registered tools…")
        self.tool_empty_state.setObjectName("Subtitle")
        layout.addWidget(self.tool_empty_state)
        layout.addWidget(self.tool_table)
        actions = QGridLayout()
        for index, (label, fn, primary) in enumerate([
            ("Refresh scan", self.refresh, False), ("Verify", self.verify_selected, False),
            ("Install", self.install_selected, True), ("Update", self.update_selected, False),
            ("Configure", self.configure_selected, False), ("View details", self.view_details, False),
        ]):
            button = self._button(card, label, fn, primary=primary)
            actions.addWidget(button, index // 3, index % 3)
            if label in {"Verify", "Install", "Update", "Configure", "View details"}:
                self.tool_action_buttons[label] = button
        self.selected_tool_label = QLabel("Selected tool: None — select a row to enable tool actions")
        self.selected_tool_label.setObjectName("Subtitle")
        layout.insertWidget(0, self.selected_tool_label)
        self.tool_table.itemSelectionChanged.connect(self._update_tool_actions)
        layout.addLayout(actions)
        page.layout().addWidget(card)
        page.layout().addStretch(1)

    def _build_dependencies(self) -> None:
        page = self.page_widgets["Dependency Checker"]
        self._heading("Dependency Checker", "Dependency diagnostics", "Compatibility stays unknown unless eSim provides verified version requirements.")
        card, layout = self._card(page, "Scan results")
        controls = QGridLayout()
        self.tool_selector = QComboBox()
        self.tool_selector.addItem("All supported tools", "all")
        for key, tool in TOOLS.items():
            self.tool_selector.addItem(tool.name, key)
        controls.addWidget(self.tool_selector, 0, 0, 1, 3)
        scan_actions = [
            ("Run scan", self.scan_selected, True),
            ("Configure path", self.configure_scan_tool, False),
            ("Official download", self.open_scan_tool_download, False),
            ("Export JSON", lambda: self.export_report("json"), False),
            ("Export Markdown", lambda: self.export_report("markdown"), False),
        ]
        for index, (label, callback, primary) in enumerate(scan_actions):
            controls.addWidget(self._button(card, label, callback, primary=primary), 1 + index // 3, index % 3)
        layout.addLayout(controls)
        self.dep_table = QTableWidget(0, 5)
        self.dep_table.setHorizontalHeaderLabels(["Tool", "Status", "Version", "Executable", "Recommended action"])
        self._prepare_table(self.dep_table)
        for column, width in enumerate((110, 155, 85, 220)):
            self.dep_table.setColumnWidth(column, width)
        self.dep_empty_state = QLabel("No scan results yet. Run a scan to check configured paths and the effective PATH.")
        self.dep_empty_state.setWordWrap(True)
        self.dep_empty_state.setObjectName("Subtitle")
        layout.addWidget(self.dep_empty_state)
        layout.addWidget(self.dep_table)
        page.layout().addWidget(card)
        page.layout().addStretch(1)

    def _build_updates(self) -> None:
        page = self.page_widgets["Update Manager"]
        self._heading("Update Manager", "Update manager", "Version sources are used only when their results can be compared reliably. Unknown means unknown.")
        card, layout = self._card(page, "Update status")
        self.update_table = QTableWidget(0, 4)
        self.update_table.setHorizontalHeaderLabels(["Tool", "Installed", "Candidate", "Status"])
        self._prepare_table(self.update_table)
        self.update_table.itemSelectionChanged.connect(self._update_tool_actions)
        self.update_empty_state = QLabel("Update status has not been checked yet.")
        self.update_empty_state.setObjectName("Subtitle")
        layout.addWidget(self.update_empty_state)
        layout.addWidget(self.update_table)
        buttons = QHBoxLayout()
        buttons.addWidget(self._button(card, "Check update status", self.refresh_updates, primary=True))
        self.update_action_button = self._button(card, "Update selected tool", self.update_selected)
        buttons.addWidget(self.update_action_button)
        layout.addLayout(buttons)
        history_card, history_layout = self._card(page, "Update operation history")
        self.update_history = QTableWidget(0, 4)
        self.update_history.setHorizontalHeaderLabels(["When", "Tool", "Result", "Message"])
        self._prepare_table(self.update_history)
        self.update_history_empty_state = QLabel("No update operations have been recorded.")
        self.update_history_empty_state.setObjectName("Subtitle")
        history_layout.addWidget(self.update_history_empty_state)
        history_layout.addWidget(self.update_history)
        page.layout().addWidget(card)
        page.layout().addWidget(history_card)
        page.layout().addStretch(1)

    def _build_settings(self) -> None:
        page = self.page_widgets["Settings"]
        self._heading("Settings", "Settings", "Configuration is stored per user. Application PATH entries affect this app only.")
        paths_card, paths_layout = self._card(page, "Executable locations")
        form = QFormLayout()
        self.path_inputs: dict[str, QLineEdit] = {}
        for key, tool in TOOLS.items():
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            field = QLineEdit(self.config.data.get("paths", {}).get(key, ""))
            field.setPlaceholderText(f"Locate {tool.name} executable or leave blank for PATH discovery")
            field.setClearButtonEnabled(True)
            self.path_inputs[key] = field
            row_layout.addWidget(field, 1)
            row_layout.addWidget(self._button(row, "Browse…", lambda checked=False, k=key: self.browse_executable(k)))
            form.addRow(tool.name, row)
        paths_layout.addLayout(form)
        row = QHBoxLayout()
        row.addWidget(self._button(paths_card, "Save paths", self.save_settings, primary=True))
        row.addWidget(self._button(paths_card, "Reset settings", self.reset_settings))
        paths_layout.addLayout(row)
        page.layout().addWidget(paths_card)

        appearance_card, appearance = self._card(page, "Appearance")
        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Color theme"))
        self.theme_selector = QComboBox()
        self.theme_selector.addItem("Dark", "dark")
        self.theme_selector.addItem("Light", "light")
        current_theme = self.config.data.get("theme", "dark")
        self.theme_selector.setCurrentIndex(1 if current_theme == "light" else 0)
        self.theme_selector.currentIndexChanged.connect(self.theme_changed)
        theme_row.addWidget(self.theme_selector)
        theme_row.addStretch(1)
        appearance.addLayout(theme_row)
        page.layout().addWidget(appearance_card)

        env_card, env_layout = self._card(page, "PATH configuration")
        env_description = QLabel("Inspect PATH entries and add an existing directory to the application or your Windows user PATH. System-wide PATH is never changed. Windows user PATH changes require a second confirmation and can be undone here.")
        env_description.setWordWrap(True)
        env_layout.addWidget(env_description)
        self.env_directory = QLineEdit()
        self.env_directory.setPlaceholderText("Existing directory to add to PATH")
        env_layout.addWidget(self.env_directory)
        env_buttons = QVBoxLayout()
        env_buttons.addWidget(self._button(env_card, "Inspect PATH", self.inspect_path))
        env_buttons.addWidget(self._button(env_card, "Add to app PATH", self.add_application_path, primary=True))
        self.user_path_add_button = self._button(env_card, "Add to Windows user PATH…", self.add_user_path)
        self.user_path_remove_button = self._button(env_card, "Undo selected user PATH entry", self.remove_user_path)
        env_buttons.addWidget(self.user_path_add_button)
        env_buttons.addWidget(self.user_path_remove_button)
        env_layout.addLayout(env_buttons)
        self.user_path_add_button.setVisible(current_platform() == "windows")
        self.user_path_remove_button.setVisible(current_platform() == "windows")
        self.path_report = QTextEdit()
        self.path_report.setReadOnly(True)
        self.path_report.setMinimumHeight(120)
        env_layout.addWidget(self.path_report)
        page.layout().addWidget(env_card)

        platform_card, platform_layout = self._card(page, "Platform and logging")
        adapter = adapter_for(self.installer.os_name)
        if adapter is None:
            manager_display = "unsupported"
        else:
            manager_display = f"{adapter.name} ({'available' if adapter.manager_available() else 'unavailable'})"
        self.platform_info = QLabel(f"Operating system: {current_platform().title()}   |   Package manager: {manager_display}")
        self.platform_info.setWordWrap(True)
        platform_layout.addWidget(self.platform_info)
        log_row = QHBoxLayout()
        log_row.addWidget(QLabel("Logging level"))
        self.log_level = QComboBox()
        for level in ("DEBUG", "INFO", "WARNING", "ERROR"):
            self.log_level.addItem(level)
        self.log_level.setCurrentText(self.config.data.get("logging", {}).get("level", "INFO"))
        self.log_level.currentTextChanged.connect(self.save_log_level)
        log_row.addWidget(self.log_level)
        log_row.addStretch(1)
        platform_layout.addLayout(log_row)
        self.config_location = QLabel(f"Settings file: {self.config.path}")
        self.config_location.setWordWrap(True)
        self.config_location.setObjectName("Subtitle")
        platform_layout.addWidget(self.config_location)
        page.layout().addWidget(platform_card)
        page.layout().addStretch(1)

    def _build_logs(self) -> None:
        page = self.page_widgets["Activity Logs"]
        self._heading("Activity Logs", "Activity", "Search your local operation history. Log files remain in your user profile.")
        card, layout = self._card(page, "Recorded events")
        controls = QHBoxLayout()
        self.log_filter = QLineEdit()
        self.log_filter.setPlaceholderText("Filter by timestamp, operation, tool, status, or message…")
        self.log_filter.setClearButtonEnabled(True)
        self.log_filter.textChanged.connect(self.refresh_logs)
        controls.addWidget(self.log_filter, 1)
        controls.addWidget(self._button(card, "Refresh", self.refresh_logs))
        controls.addWidget(self._button(card, "Export", self.export_logs))
        controls.addWidget(self._button(card, "Clear…", self.clear_logs))
        layout.addLayout(controls)
        self.log_table = QTableWidget(0, 6)
        self.log_table.setHorizontalHeaderLabels(["Timestamp", "Severity", "Operation", "Tool", "Status", "Message"])
        self._prepare_table(self.log_table)
        self.logs_empty_state = QLabel("No activity has been recorded yet.")
        self.logs_empty_state.setObjectName("Subtitle")
        layout.addWidget(self.logs_empty_state)
        layout.addWidget(self.log_table)
        page.layout().addWidget(card)

    def _build_about(self) -> None:
        page = self.page_widgets["About"]
        self._heading("About", "eSim Automated Tool Manager", "A separate desktop utility for inspecting and managing eSim's external EDA dependencies.")
        card, layout = self._card(page, "Project information")
        for label, value in [
            ("Purpose", "Detect and safely manage KiCad and Ngspice installations without changing eSim source code."),
            ("Platforms", "Windows 11 and Ubuntu/Linux detection; package operations are adapter- and permission-dependent."),
            ("Technology", "Python 3.11+, PySide6, QRunnable background workers, JSON user settings."),
            ("Version", "0.1.0 (prototype)"),
            ("Screening context", "FOSSEE eSim Winter Internship 2026 screening task prototype. This project does not claim official FOSSEE endorsement."),
            ("Important limits", "Compatibility requirements are not configured. Windows Ngspice installation is manual. Update status is only shown when a trustworthy source is available."),
        ]:
            title = QLabel(label)
            title.setStyleSheet("font-weight:600; background:transparent; border:0;")
            body = QLabel(value)
            body.setWordWrap(True)
            body.setObjectName("Subtitle")
            layout.addWidget(title)
            layout.addWidget(body)
        page.layout().addWidget(card)

    @staticmethod
    def _prepare_table(table: QTableWidget) -> None:
        table.setAlternatingRowColors(True)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.verticalHeader().hide()
        table.setWordWrap(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        widths = {
            4: [90, 90, 90, 220],
            5: [90, 65, 100, 125, 175],
            6: [100, 70, 75, 90, 70, 170],
        }.get(table.columnCount(), [])
        for column, width in enumerate(widths):
            table.setColumnWidth(column, width)
        table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setStretchLastSection(True)
        table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        table.setMinimumHeight(175)

    def navigate(self, name: str) -> None:
        for index in range(self.nav.count()):
            if self.nav.item(index).data(Qt.ItemDataRole.UserRole) == name:
                self.nav.setCurrentRow(index)
                return

    def apply_theme(self, theme: str) -> None:
        theme = theme if theme in THEMES else "dark"
        self.setStyleSheet(THEMES[theme])
        self.config.data["theme"] = theme
        if hasattr(self, "metric_labels"):
            self._apply_metric_colors()
        if getattr(self, "scans", None) and hasattr(self, "tool_status_row"):
            self._refresh_tool_status_cards()

    def _apply_metric_colors(self) -> None:
        colors = {
            "verified": "#34d399" if self.config.data.get("theme") == "dark" else "#15803d",
            "missing": "#fbbf24" if self.config.data.get("theme") == "dark" else "#a16207",
            "attention": "#f87171" if self.config.data.get("theme") == "dark" else "#b91c1c",
        }
        for key, (metric, _detail) in self.metric_labels.items():
            metric.setStyleSheet(f"color:{colors[key]};")
            count = int(metric.text()) if metric.text().isdigit() else 0
            if key == "verified":
                icon_kind = QStyle.StandardPixmap.SP_DialogApplyButton if count else QStyle.StandardPixmap.SP_MessageBoxQuestion
            elif key == "missing":
                icon_kind = QStyle.StandardPixmap.SP_MessageBoxWarning if count else QStyle.StandardPixmap.SP_MessageBoxInformation
            else:
                icon_kind = QStyle.StandardPixmap.SP_MessageBoxCritical if count else QStyle.StandardPixmap.SP_MessageBoxInformation
            self.metric_icon_labels[key].setPixmap(self.style().standardIcon(icon_kind).pixmap(20, 20))

    def theme_changed(self) -> None:
        theme = self.theme_selector.currentData()
        self.apply_theme(theme)
        try:
            self.config.data["theme"] = theme
            self.config.save()
            self.busy_label.setText(f"{theme.title()} theme saved")
            self.activity.record("configuration", "Appearance", "saved", f"Theme set to {theme}")
            self.refresh_logs()
        except Exception as exc:
            QMessageBox.warning(self, "Theme not saved", str(exc))

    def save_log_level(self, level: str) -> None:
        self.config.data.setdefault("logging", {})["level"] = level
        try:
            self.config.save()
            self.activity.logger.setLevel(level)
            self.activity.record("configuration", "Logging level", "saved", f"Logging level set to {level}")
            self.refresh_logs()
        except Exception as exc:
            QMessageBox.warning(self, "Logging preference not saved", str(exc))

    def _async(self, label: str, function, callback) -> bool:
        if self._active_worker is not None:
            self.busy_label.setText("Wait for the current operation to finish")
            return False
        worker = BackgroundWorker(function, label)
        self._active_worker = worker
        worker.signals.started.connect(self._operation_started)
        worker.signals.finished.connect(lambda result, w=worker: self._finish_worker(w, callback, result))
        worker.signals.failed.connect(lambda message, w=worker: self._fail_worker(w, message))
        self.pool.start(worker)
        return True

    def _operation_started(self, label: str) -> None:
        self.busy_label.setText(label)
        self.progress.show()
        for button in self._busy_controls:
            button.setEnabled(False)

    def _finish_worker(self, worker, callback, result) -> None:
        if worker is not self._active_worker:
            return
        self._active_worker = None
        self._operation_idle()
        try:
            callback(result)
        except Exception as exc:
            self._show_error("Could not update the screen", str(exc))

    def _fail_worker(self, worker, message: str) -> None:
        if worker is not self._active_worker:
            return
        self._active_worker = None
        self._operation_idle()
        self.activity.record("operation error", worker.label, "error", message)
        self.refresh_logs()
        self._show_error("Operation failed", message)

    def _operation_idle(self) -> None:
        self.progress.hide()
        self.busy_label.setText("Ready")
        for button in self._busy_controls:
            button.setEnabled(True)
        self._update_tool_actions()

    def _show_error(self, title: str, message: str) -> None:
        self.busy_label.setText(f"{title}: {message}")
        QMessageBox.critical(self, title, message)

    def refresh(self) -> None:
        self._async("Scanning tools…", self.checker.scan, lambda scans: self._scan_complete(scans, "All tools"))

    def _recommendation(self, scan) -> str:
        if scan.status.value == "Missing":
            if self.installer.os_name == "windows" and scan.key == "ngspice":
                return "Download Ngspice from its official page, install it manually, configure its executable path, then rescan."
            return f"Download {scan.name} from its official page, configure its executable path if needed, then rescan."
        if scan.status.value == "Configuration error":
            return "Choose an existing executable file in Settings, or clear the override to search PATH."
        if scan.status.value == "Verification failed":
            return "Check executable permissions and run the version command manually."
        if scan.status.value == "Unknown or not checked":
            return "Rescan; confirm that this executable supports the configured version argument."
        if scan.status.value == "Version incompatible":
            return "No verified compatibility range is configured; check eSim's supported-tool documentation."
        return "Executable and version verified; compatibility remains unknown."

    def _show_scans(self, scans) -> None:
        self.scans = scans
        self.last_scan_at = self._format_timestamp(datetime.now().astimezone())
        self._populate_tool_table()
        self._populate_dependency_table(scans)
        verified = sum(s.status.value == "Installed and verified" for s in scans)
        missing = sum(s.status.value == "Missing" for s in scans)
        attention = sum(s.status.value in {"Verification failed", "Configuration error", "Version incompatible"} for s in scans)
        unknown = sum(s.status.value in {"Unknown or not checked", "Not checked"} for s in scans)
        self.metric_labels["verified"][0].setText(str(verified))
        self.metric_labels["verified"][1].setText(f"{len(scans)} of {len(TOOLS)} tools scanned")
        self.metric_labels["missing"][0].setText(str(missing))
        self.metric_labels["missing"][1].setText(f"Missing in {len(scans)} scanned results")
        self.metric_labels["attention"][0].setText(str(attention))
        self.metric_labels["attention"][1].setText(f"Need review · {unknown} unknown or not checked")
        self._refresh_tool_status_cards()
        self.busy_label.setText(f"Last scan: {self.last_scan_at}")
        self.refresh_logs()

    @staticmethod
    def _format_timestamp(value: datetime) -> str:
        local = value.astimezone()
        offset = local.strftime("%z")
        zone = f"UTC{offset[:3]}:{offset[3:]}" if len(offset) == 5 else "Local time"
        clock = local.strftime("%d %b %Y, %I:%M %p").replace(", 0", ", ", 1)
        return f"{clock} {zone}"

    def _scan_complete(self, scans, scope: str, *, merge: bool = False, operation: str = "dependency scan") -> None:
        if merge:
            by_key = {scan.key: scan for scan in self.scans}
            by_key.update({scan.key: scan for scan in scans})
            display_scans = [by_key[key] for key in TOOLS if key in by_key]
        else:
            display_scans = scans
        status_summary = ", ".join(f"{scan.name}: {scan.status.value}" for scan in scans)
        overall = "completed" if scans and all(scan.status.value not in {"Verification failed", "Configuration error"} for scan in scans) else "attention"
        self.activity.record(operation, scope, overall, status_summary or "No scan results returned")
        self._show_scans(display_scans)

    def _refresh_tool_status_cards(self) -> None:
        while self.tool_status_row.count():
            item = self.tool_status_row.takeAt(0)
            widget = item.widget()
            if widget:
                for button in widget.findChildren(QPushButton):
                    if button in self._busy_controls:
                        self._busy_controls.remove(button)
                widget.deleteLater()
        by_key = {scan.key: scan for scan in self.scans}
        for key, tool in TOOLS.items():
            card, layout = self._card(self.page_widgets["Dashboard"], tool.name)
            scan = by_key.get(key)
            status = scan.status.value if scan else "Not checked"
            version = scan.version if scan and scan.version else "Version unknown"
            icon_kind = (QStyle.StandardPixmap.SP_DialogApplyButton if status == "Installed and verified"
                         else QStyle.StandardPixmap.SP_MessageBoxWarning if status == "Missing"
                         else QStyle.StandardPixmap.SP_MessageBoxCritical if status in {"Verification failed", "Configuration error", "Version incompatible"}
                         else QStyle.StandardPixmap.SP_MessageBoxQuestion)
            state_row = QHBoxLayout()
            icon = QLabel()
            icon.setPixmap(self.style().standardIcon(icon_kind).pixmap(18, 18))
            icon.setAccessibleName(f"{tool.name} {status} icon")
            state_row.addWidget(icon)
            label = QLabel(f"{status}\n{version}")
            label.setWordWrap(True)
            label.setStyleSheet(f"color:{self._status_color(status)}; background:transparent; border:0;")
            label.setAccessibleName(f"{tool.name} status: {status}")
            state_row.addWidget(label, 1)
            layout.addLayout(state_row)
            if not scan or scan.status.value == "Missing":
                actions = QVBoxLayout()
                configure = self._button(card, "Configure path", lambda checked=False, k=key: self.configure_tool_path(k))
                download = self._button(card, "Official download", lambda checked=False, k=key: self.open_official_download(k))
                configure.setMinimumHeight(32)
                download.setMinimumHeight(32)
                actions.addWidget(configure)
                actions.addWidget(download)
                if scan and scan.status.value == "Missing" and self._automatic_install_supported(key):
                    install = self._button(card, f"Install with {self.installer.adapter_name}", lambda checked=False, k=key: self._dashboard_install(k), primary=True)
                    install.setMinimumHeight(32)
                    actions.addWidget(install)
                layout.addLayout(actions)
            if scan and scan.status.value == "Missing" and not self._automatic_install_supported(key):
                note = QLabel(self._automatic_install_issue(key))
                note.setWordWrap(True)
                note.setObjectName("Subtitle")
                layout.addWidget(note)
            self.tool_status_row.addWidget(card, 1)
        self._refresh_dashboard_activity()

    def _refresh_dashboard_activity(self) -> None:
        entries = self.activity.read_entries()[-5:]
        if not entries:
            self.dashboard_activity.setText("No recent activity yet. Completed scans and user-confirmed operations will appear here.")
            return
        lines = []
        for entry in reversed(entries):
            stamp = self._friendly_log_timestamp(entry["timestamp"])
            lines.append(f"{stamp}  ·  {entry['operation']} — {entry['tool']}: {entry['status']}")
        self.dashboard_activity.setText("\n".join(lines))

    def _dashboard_install(self, key: str) -> None:
        self._select_key(key)
        self.navigate("Manage Tools")
        self.install_selected()

    @staticmethod
    def _friendly_log_timestamp(value: str) -> str:
        try:
            parsed = datetime.strptime(value, "%Y-%m-%d %H:%M:%S,%f").astimezone()
            return MainWindow._format_timestamp(parsed)
        except (ValueError, TypeError):
            return value or "Time unknown"

    def _populate_tool_table(self) -> None:
        self.tool_table.setRowCount(len(self.scans))
        self.tool_empty_state.setVisible(not self.scans)
        for row, scan in enumerate(self.scans):
            values = [scan.name, scan.version or "—", scan.status.value, scan.executable or "Not found",
                      self.update_results.get(scan.key, {}).get("status", "Not checked")]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, scan.key)
                if col == 2:
                    item.setForeground(QColor(self._status_color(scan.status.value)))
                self.tool_table.setItem(row, col, item)
        self._update_tool_actions()

    def _populate_dependency_table(self, scans) -> None:
        self.dep_table.setRowCount(len(scans))
        self.dep_empty_state.setVisible(not scans)
        for row, scan in enumerate(scans):
            values = [scan.name, scan.status.value, scan.version or "Unknown", scan.executable or "Not found", self._recommendation(scan)]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 1:
                    item.setForeground(QColor(self._status_color(scan.status.value)))
                self.dep_table.setItem(row, col, item)

    def _status_color(self, status: str) -> str:
        light = self.config.data.get("theme") == "light"
        if status == "Installed and verified":
            return "#15803d" if light else "#34d399"
        if status == "Missing":
            return "#a16207" if light else "#fbbf24"
        if status in {"Verification failed", "Configuration error", "Version incompatible"}:
            return "#b91c1c" if light else "#f87171"
        return "#475569" if light else "#93c5fd"

    def selected_key(self) -> str | None:
        if self.pages.currentIndex() == 3:
            row = self.update_table.currentRow()
            item = self.update_table.item(row, 0) if row >= 0 else None
            return item.data(Qt.ItemDataRole.UserRole) if item else None
        row = self.tool_table.currentRow()
        if row < 0:
            return None
        item = self.tool_table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _automatic_install_supported(self, key: str) -> bool:
        return not self._automatic_install_issue(key)

    def _automatic_install_issue(self, key: str) -> str:
        if key not in TOOLS:
            return "Automatic installation is unavailable for this tool."
        if not TOOLS[key].package_ids.get(self.installer.os_name):
            return f"Automatic installation is unsupported for {TOOLS[key].name} on {self.installer.os_name}. Use the official download."
        adapter = adapter_for(self.installer.os_name)
        if adapter is None:
            return f"Automatic installation is unsupported on {self.installer.os_name}. Use the official download."
        if not adapter.manager_available():
            return f"{adapter.name} is unavailable. Use the official download or configure it, then retry."
        return ""

    def _update_tool_actions(self, *_args) -> None:
        if not self.tool_action_buttons:
            return
        key = self.selected_key()
        scan = next((item for item in self.scans if item.key == key), None) if key else None
        supported = bool(key and self._automatic_install_supported(key))
        busy = self._active_worker is not None
        if self.selected_tool_label:
            self.selected_tool_label.setText(
                f"Selected tool: {TOOLS[key].name}" if key else "Selected tool: None — select a row to enable tool actions"
            )
        has_selection = key is not None
        states = {
            "Verify": has_selection,
            "Install": has_selection and supported and (scan is None or scan.status.value == "Missing"),
            "Update": has_selection and supported and bool(scan and scan.executable),
            "Configure": has_selection,
            "View details": has_selection and scan is not None,
        }
        help_text = {
            "Verify": "Select a tool to run its read-only version check.",
            "Install": ("Checks exact package availability before asking for confirmation." if supported
                        else self._automatic_install_issue(key) if key else "Select a tool first."),
            "Update": ("Requires a detected installation and a supported package manager." if supported
                       else self._automatic_install_issue(key) if key else "Select a tool first."),
            "Configure": "Select a tool to edit its executable path in Settings.",
            "View details": "Refresh scan results before opening diagnostics." if scan is None else "Show scan and platform diagnostics.",
        }
        for name, button in self.tool_action_buttons.items():
            button.setEnabled(bool(states[name] and not busy))
            button.setToolTip(help_text[name])
        if self.update_action_button is not None:
            can_update = bool(key and supported and scan and scan.executable)
            self.update_action_button.setEnabled(can_update and not busy)
            self.update_action_button.setToolTip(
                "Select an installed tool with a supported package manager to update it."
                if can_update else (self._automatic_install_issue(key) if key else
                                    "Select an installed tool with an approved package manager to enable update.")
            )

    def configure_tool_path(self, key: str) -> None:
        if key not in self.path_inputs:
            return
        self.navigate("Settings")
        self.path_inputs[key].setFocus(Qt.FocusReason.OtherFocusReason)
        self.path_inputs[key].selectAll()

    def configure_scan_tool(self) -> None:
        key = self.tool_selector.currentData()
        if key == "all":
            self._show_info("Choose a tool", "Select KiCad or Ngspice before configuring its executable path.")
            return
        self.configure_tool_path(key)

    def _open_official_download(self, key: str) -> None:
        tool = TOOLS[key]
        self.activity.record("official download opened", tool.name, "requested", tool.official_url)
        self.refresh_logs()
        if not QDesktopServices.openUrl(QUrl(tool.official_url)):
            self._show_error("Could not open official page", f"Open this official page in your browser:\n{tool.official_url}")

    def open_official_download(self, key: str) -> None:
        self._open_official_download(key)

    def open_scan_tool_download(self) -> None:
        key = self.tool_selector.currentData()
        if key == "all":
            self._show_info("Choose a tool", "Select KiCad or Ngspice before opening its official download page.")
            return
        self._open_official_download(key)

    def _select_key(self, key: str) -> None:
        for row in range(self.tool_table.rowCount()):
            if self.tool_table.item(row, 0).data(Qt.ItemDataRole.UserRole) == key:
                self.tool_table.selectRow(row)
                return

    def verify_selected(self) -> None:
        key = self.selected_key()
        if not key:
            self._show_info("Select a tool", "Select a tool row before verifying.")
            return
        def done(scan):
            self._scan_complete([scan], scan.name, merge=True, operation="verify")
        self._async(f"Verifying {TOOLS[key].name}…", lambda: self.detector.scan(key), done)

    def _operate(self, update: bool = False) -> None:
        key = self.selected_key()
        if not key:
            self._show_info("Select a tool", "Select a tool row before continuing.")
            return
        tool = TOOLS[key]
        verb = "update" if update else "install"
        preview = self.installer.command_preview(key, update)
        if not preview:
            self._show_info("Operation unavailable", f"{tool.name} cannot be managed automatically on {self.installer.os_name}.\n\nUse the official download page: {tool.official_url}")
            return
        adapter = adapter_for(self.installer.os_name)
        if not adapter or not adapter.manager_available():
            self._show_info("Package manager unavailable", f"{self.installer.adapter_name} is unavailable. Use the official download page:\n{tool.official_url}")
            return
        package = tool.package_ids.get(self.installer.os_name)
        if not package:
            self._show_info("Operation unavailable", f"No approved package identity is configured for {tool.name} on {self.installer.os_name}. Use the official download page:\n{tool.official_url}")
            return

        def package_checked(result):
            available, message = result
            if not available:
                self.activity.record("package availability check", tool.name, "unavailable", message)
                self.refresh_logs()
                self._show_info("Package check not confirmed", f"The exact approved package could not be confirmed as available. No installation was attempted.\n\n{message}\n\nOfficial page: {tool.official_url}")
                return
            answer = QMessageBox.question(self, f"Confirm {verb}", f"{verb.title()} {tool.name} using {self.installer.adapter_name}?\n\nCommand preview:\n{' '.join(preview)}\n\nPackage metadata was found. This can modify installed software. The package identity is fixed and allowlisted.")
            if answer != QMessageBox.StandardButton.Yes:
                self.activity.record(f"{verb} confirmation", tool.name, "cancelled", "User declined the operation")
                self.refresh_logs()
                return

            def done(operation_result):
                if operation_result.success:
                    self._show_info(f"{verb.title()} verified", operation_result.message)
                else:
                    QMessageBox.warning(self, f"{verb.title()} not completed", operation_result.message)
                self._async("Refreshing tool status…", self.checker.scan, lambda scans: (self._show_scans(scans), self.refresh_updates()))
            self._async(f"Running {verb} for {tool.name}…", lambda: self.installer.install(key, confirmed=True, update=update), done)

        self._async(f"Checking approved package availability for {tool.name}…", lambda: adapter.package_available(package), package_checked)

    def install_selected(self) -> None:
        self._operate(False)

    def update_selected(self) -> None:
        self._operate(True)

    def configure_selected(self) -> None:
        key = self.selected_key()
        if not key:
            self._show_info("Select a tool", "Select a tool row before configuring its executable path.")
            return
        self.configure_tool_path(key)

    def view_details(self) -> None:
        key = self.selected_key()
        if not key:
            self._show_info("Select a tool", "Select a tool row to view its diagnostics.")
            return
        scan = next((item for item in self.scans if item.key == key), None)
        if not scan:
            self._show_info("Not scanned", "Refresh the dependency scan first.")
            return
        detail = (f"Tool: {scan.name}\nStatus: {scan.status.value}\nVersion: {scan.version or 'Unknown'}\n"
                  f"Executable: {scan.executable or 'Not found'}\nChecked: {scan.checked_at or 'Unknown'}\n"
                  f"Platform: {self.installer.os_name}\nAutomatic installation: {'Supported via ' + self.installer.adapter_name if self._automatic_install_supported(key) else 'Not supported'}\n"
                  f"Update status: {self.update_results.get(key, {}).get('status', 'Not checked')}\n"
                  f"Diagnostic: {scan.message}\n\nRecommendation: {self._recommendation(scan)}\n"
                  f"Official download: {TOOLS[key].official_url}\nCompatibility: Unknown; no verified compatibility metadata is configured.")
        QMessageBox.information(self, f"{scan.name} details", detail)

    def scan_all(self) -> None:
        self._async("Scanning all dependencies…", self.checker.scan, lambda scans: self._scan_complete(scans, "All tools"))

    def scan_selected(self) -> None:
        key = self.tool_selector.currentData()
        if key == "all":
            self.scan_all()
            return
        def done(scan):
            self._scan_complete([scan], scan.name, merge=True)
        self._async(f"Scanning {TOOLS[key].name}…", lambda: self.detector.scan(key), done)

    def refresh_updates(self) -> None:
        def done(rows):
            self.update_results = {key: info for key, _, info in rows}
            self.update_table.setRowCount(len(rows))
            for row, (key, name, info) in enumerate(rows):
                for col, value in enumerate([name, info["current"] or "Unknown", info["available"] or "Unknown", info["status"]]):
                    item = QTableWidgetItem(value)
                    item.setData(Qt.ItemDataRole.UserRole, key)
                    self.update_table.setItem(row, col, item)
            self.update_empty_state.setVisible(not rows)
            self._populate_tool_table()
            self._refresh_update_history()
        self._async("Checking update sources…", lambda: [(key, TOOLS[key].name, self.updates.check(key)) for key in TOOLS], done)

    def _refresh_update_history(self) -> None:
        entries = [entry for entry in self.activity.read_entries() if entry["operation"].lower() == "update"]
        self.update_history.setRowCount(len(entries))
        self.update_history_empty_state.setVisible(not entries)
        for row, entry in enumerate(reversed(entries[-100:])):
            values = [self._friendly_log_timestamp(entry["timestamp"]), entry["tool"], entry["status"], entry["message"]]
            for col, value in enumerate(values):
                self.update_history.setItem(row, col, QTableWidgetItem(value))

    def export_report(self, fmt: str) -> None:
        if not self.scans:
            self._show_info("No scan results", "Run a dependency scan before exporting a report.")
            return
        extension = "json" if fmt == "json" else "md"
        path, _ = QFileDialog.getSaveFileName(self, "Export dependency report", f"dependency-report.{extension}", "JSON (*.json);;Markdown (*.md)")
        if not path:
            return
        try:
            recommendations = {scan.key: self._recommendation(scan) for scan in self.scans}
            self.checker.export(self.scans, Path(path), fmt, recommendations)
            self._show_info("Report exported", f"Dependency report saved to:\n{path}")
        except Exception as exc:
            self._show_error("Report export failed", str(exc))

    def browse_executable(self, key: str) -> None:
        path, _ = QFileDialog.getOpenFileName(self, f"Select {TOOLS[key].name} executable")
        if path:
            self.path_inputs[key].setText(path)

    def save_settings(self) -> None:
        paths = {key: box.text().strip() for key, box in self.path_inputs.items() if box.text().strip()}
        invalid = [path for path in paths.values() if not valid_executable(path)]
        if invalid:
            QMessageBox.warning(self, "Invalid executable path", "Choose an existing executable file:\n\n" + "\n".join(invalid))
            return
        self.config.data["paths"] = paths
        try:
            self.config.save()
            self.detector.configured_paths = paths
            self.activity.record("configuration", "Executable paths", "saved", f"Configured paths updated for {len(paths)} tool(s)")
            self.busy_label.setText("Executable settings saved")
            self.refresh_logs()
            self.refresh()
        except Exception as exc:
            self._show_error("Settings could not be saved", str(exc))

    def reset_settings(self) -> None:
        if QMessageBox.question(self, "Reset settings", "Clear executable overrides, app-scoped PATH entries, and restore the dark theme? Existing Windows user PATH entries are not removed; use the explicit undo action first.") != QMessageBox.StandardButton.Yes:
            return
        managed = list(self.config.data.get("managed_user_path_entries", []))
        app_entries = list(self.config.data.get("application_path_entries", []))
        self.config.reset()
        self.config.data["managed_user_path_entries"] = managed
        self.config.save()
        normalized_app = {os.path.normcase(os.path.normpath(entry)) for entry in app_entries}
        os.environ["PATH"] = os.pathsep.join(entry for entry in os.environ.get("PATH", "").split(os.pathsep)
                                                if os.path.normcase(os.path.normpath(entry)) not in normalized_app)
        self.detector.configured_paths = {}
        self.activity.record("configuration", "Application settings", "reset", "Executable overrides and app-scoped PATH reset; Windows user PATH preserved")
        self.refresh_logs()
        for field in self.path_inputs.values():
            field.clear()
        self.theme_selector.setCurrentIndex(0)
        self.apply_theme("dark")
        self.path_report.clear()
        self.refresh()

    def inspect_path(self) -> None:
        rows = self.environment.path_entries()
        lines = [f"{index:02d}. {'DUPLICATE · ' if row['duplicate'] else ''}{'OK' if row['exists'] else 'MISSING'} · {row['path']}" for index, row in enumerate(rows, 1)]
        app_entries = self.config.data.get("application_path_entries", [])
        managed = self.config.data.get("managed_user_path_entries", [])
        lines += ["", "App-scoped entries:", *(app_entries or ["None"]), "", "App-managed Windows user PATH entries:", *(managed or ["None"]) ]
        self.path_report.setPlainText("\n".join(lines))

    def add_application_path(self) -> None:
        try:
            directory = str(self.environment.validate_directory(self.env_directory.text()))
        except Exception as exc:
            QMessageBox.warning(self, "Invalid PATH directory", str(exc))
            return
        entries = self.config.data.setdefault("application_path_entries", [])
        key = os.path.normcase(os.path.normpath(directory))
        if any(os.path.normcase(os.path.normpath(item)) == key for item in entries):
            self._show_info("Already configured", "This directory is already in the application's PATH.")
            return
        if QMessageBox.question(self, "Add to app PATH", f"Add this existing directory to PATH for eSim Tool Manager only?\n\n{directory}\n\nThis does not change Windows or Linux environment settings.") != QMessageBox.StandardButton.Yes:
            return
        entries.append(directory)
        try:
            self.config.save()
            current = os.environ.get("PATH", "")
            os.environ["PATH"] = os.pathsep.join([directory, current]).strip(os.pathsep)
            self.activity.record("configuration", "Application PATH", "saved", f"Added {directory}")
            self.refresh_logs()
            self._show_info("App PATH updated", "The directory is active for this application and will be applied on its next launch.")
            self.inspect_path()
        except Exception as exc:
            entries.remove(directory)
            self._show_error("PATH setting could not be saved", str(exc))

    def add_user_path(self) -> None:
        try:
            directory = str(self.environment.validate_directory(self.env_directory.text()))
        except Exception as exc:
            QMessageBox.warning(self, "Invalid PATH directory", str(exc))
            return
        if QMessageBox.question(self, "Change Windows user PATH", f"Add this directory to your current Windows user PATH?\n\n{directory}\n\nOnly your user PATH is changed; system PATH is untouched. This can affect newly opened apps and terminals. You can undo this individual entry here.") != QMessageBox.StandardButton.Yes:
            return
        managed = self.config.data.setdefault("managed_user_path_entries", [])
        already_tracked = directory in managed
        try:
            result = self.environment.add_user_path(directory, confirmed=True)
            if result.startswith("Directory is already"):
                self.path_report.setPlainText(result)
                self._show_info("Already in PATH", result)
                return
            if directory not in managed:
                managed.append(directory)
            self.config.save()
            self.activity.record("configuration", "Windows user PATH", "saved", f"Added {directory}")
            self.refresh_logs()
            self.path_report.setPlainText(result)
        except Exception as exc:
            if "Added" in locals().get("result", ""):
                try:
                    self.environment.remove_user_path(directory, confirmed=True)
                except Exception:
                    pass
            if not already_tracked and directory in managed:
                managed.remove(directory)
            self._show_error("User PATH was not changed", str(exc))

    def remove_user_path(self) -> None:
        managed = self.config.data.get("managed_user_path_entries", [])
        if not managed:
            self._show_info("No managed user PATH entries", "Add a Windows user PATH entry through this page before using undo.")
            return
        directory, accepted = self._choose_item("Undo user PATH entry", "Select the app-managed entry to remove:", managed)
        if not accepted or not directory:
            return
        if QMessageBox.question(self, "Undo user PATH change", f"Remove only this entry from your current Windows user PATH?\n\n{directory}") != QMessageBox.StandardButton.Yes:
            return
        try:
            result = self.environment.remove_user_path(directory, confirmed=True)
            managed.remove(directory)
            self.config.save()
            self.activity.record("configuration", "Windows user PATH", "undone", f"Removed {directory}")
            self.refresh_logs()
            self.path_report.setPlainText(result)
        except Exception as exc:
            self._show_error("Could not undo user PATH entry", str(exc))

    def _choose_item(self, title: str, prompt: str, choices: list[str]) -> tuple[str, bool]:
        from PySide6.QtWidgets import QInputDialog
        return QInputDialog.getItem(self, title, prompt, choices, 0, False)

    def refresh_logs(self) -> None:
        if not hasattr(self, "log_table"):
            return
        entries = self.activity.read_entries()
        query = self.log_filter.text().strip().casefold()
        if query:
            entries = [entry for entry in entries if query in " ".join(entry.values()).casefold()]
        self.log_table.setRowCount(len(entries))
        self.logs_empty_state.setVisible(not entries)
        for row, entry in enumerate(reversed(entries[-500:])):
            values = [self._friendly_log_timestamp(entry["timestamp"]), entry["severity"], entry["operation"], entry["tool"], entry["status"], entry["message"]]
            for col, value in enumerate(values):
                self.log_table.setItem(row, col, QTableWidgetItem(value))
        if hasattr(self, "dashboard_activity"):
            self._refresh_dashboard_activity()
        if hasattr(self, "update_history"):
            self._refresh_update_history()

    def export_logs(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export activity logs", "esim-tool-manager.log", "Log files (*.log);;Text files (*.txt)")
        if path:
            try:
                Path(path).write_text("\n".join(self.activity.read()), encoding="utf-8")
                self._show_info("Logs exported", f"Activity log saved to:\n{path}")
            except Exception as exc:
                self._show_error("Log export failed", str(exc))

    def clear_logs(self) -> None:
        if QMessageBox.question(self, "Clear activity history", "Permanently clear all local application activity logs?") == QMessageBox.StandardButton.Yes:
            try:
                self.activity.clear()
                self.refresh_logs()
                self._show_info("Activity cleared", "The local application log was cleared.")
            except Exception as exc:
                self._show_error("Could not clear activity", str(exc))

    def _show_info(self, title: str, message: str) -> None:
        self.busy_label.setText(message.replace("\n", " ")[:160])
        QMessageBox.information(self, title, message)
