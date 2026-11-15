"""Targeted regressions for the final dashboard and tool-selection refinements."""
import json
import os
import threading
import time
from datetime import datetime, timezone

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QPushButton, QTableWidgetItem, QMessageBox
from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices

from app.core.dependency_checker import DependencyChecker
from app.gui.main_window import MainWindow
from app.models.tool import ToolScan, ToolStatus


def _window(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.pool.waitForDone(5000)
    app.processEvents()
    window.activity.clear()
    return app, window


def test_settings_platform_display_marks_unlaunchable_manager_unavailable(tmp_path, monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(
        "app.gui.main_window.adapter_for",
        lambda _os: SimpleNamespace(name="winget", manager_available=lambda: False),
    )
    app, window = _window(tmp_path, monkeypatch)
    try:
        assert "Package manager: winget (unavailable)" in window.platform_info.text()
        window.tool_table.selectRow(0)
        app.processEvents()
        assert "winget is unavailable" in window.tool_action_buttons["Install"].toolTip()
    finally:
        window.close()
        app.processEvents()


def test_dashboard_scan_counts_logging_icon_and_local_timestamp(tmp_path, monkeypatch):
    app, window = _window(tmp_path, monkeypatch)
    try:
        scans = [ToolScan("kicad", "KiCad", ToolStatus.MISSING, message="Not found")]
        window._scan_complete(scans, "KiCad")
        app.processEvents()
        assert window.metric_labels["verified"][0].text() == "0"
        assert window.metric_labels["missing"][0].text() == "1"
        assert window.metric_labels["attention"][0].text() == "0"
        assert "1 of 2 tools scanned" in window.metric_labels["verified"][1].text()
        window.theme_selector.setCurrentIndex(1)
        assert "#15803d" in window.metric_labels["verified"][0].styleSheet()
        assert window.config.data["theme"] == "light"
        assert window.activity.read_entries()[0]["operation"] == "dependency scan"
        assert "KiCad: Missing" in window.activity.read_entries()[0]["message"]
        stamp = window._format_timestamp(datetime(2026, 11, 15, 14, 40, 43, tzinfo=timezone.utc))
        assert "15 Nov 2026" in stamp and "PM" in stamp and stamp.rsplit(" ", 1)[-1].startswith("UTC")
        assert not window.windowIcon().isNull()
        assert os.path.isfile(window._icon_path())
        assert any(button.text() == "Official download" for button in window.findChildren(QPushButton))
    finally:
        window.close()
        app.processEvents()


def test_manage_tool_actions_follow_selection_and_platform_support(tmp_path, monkeypatch):
    app, window = _window(tmp_path, monkeypatch)
    try:
        window.installer.os_name = "unsupported"
        window._show_scans([
            ToolScan("kicad", "KiCad", ToolStatus.MISSING, message="Not found"),
            ToolScan("ngspice", "Ngspice", ToolStatus.UNKNOWN, message="Not checked"),
        ])
        window.navigate("Manage Tools")
        assert window.tool_action_buttons["Verify"].isEnabled() is False
        assert window.tool_action_buttons["Install"].isEnabled() is False
        assert window.tool_action_buttons["Update"].isEnabled() is False
        assert next(button for button in window.findChildren(QPushButton) if button.text() == "Refresh scan").isEnabled()
        window.tool_table.selectRow(0)
        app.processEvents()
        assert window.selected_tool_label.text() == "Selected tool: KiCad"
        assert window.tool_action_buttons["Verify"].isEnabled()
        assert window.tool_action_buttons["Configure"].isEnabled()
        assert window.tool_action_buttons["View details"].isEnabled()
        assert not window.tool_action_buttons["Install"].isEnabled()
        assert "unsupported" in window.tool_action_buttons["Install"].toolTip()
    finally:
        window.close()
        app.processEvents()


def test_dependency_reports_are_saved_and_reopen_with_recommendations(tmp_path):
    scan = ToolScan("ngspice", "Ngspice", ToolStatus.MISSING, message="Executable not found", checked_at="2026-11-15T09:10:00+00:00")
    recommendation = "Download from the official page, configure path, then rescan."
    json_path = tmp_path / "scan.json"
    markdown_path = tmp_path / "scan.md"
    DependencyChecker.export([scan], json_path, "json", {"ngspice": recommendation})
    DependencyChecker.export([scan], markdown_path, "markdown", {"ngspice": recommendation})
    reopened = json.loads(json_path.read_text(encoding="utf-8"))
    assert reopened[0]["checked_at"] == scan.checked_at
    assert reopened[0]["status"] == "Missing"
    assert reopened[0]["recommendation"] == recommendation
    markdown = markdown_path.read_text(encoding="utf-8")
    assert "Checked at (UTC)" in markdown
    assert scan.checked_at in markdown
    assert recommendation in markdown


def test_official_download_opens_only_after_click_and_logs_request(tmp_path, monkeypatch):
    app, window = _window(tmp_path, monkeypatch)
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url.toString()) or True)
    try:
        assert opened == []
        window.open_official_download("kicad")
        app.processEvents()
        assert opened == ["https://www.kicad.org/download/"]
        entry = window.activity.read_entries()[0]
        assert entry["operation"] == "official download opened"
        assert entry["status"] == "requested"
    finally:
        window.close()
        app.processEvents()


def test_verify_activity_is_recorded_once(tmp_path, monkeypatch):
    app, window = _window(tmp_path, monkeypatch)
    try:
        scan = ToolScan("kicad", "KiCad", ToolStatus.MISSING, message="Not found")
        window._scan_complete([scan], "KiCad", merge=True, operation="verify")
        assert len(window.activity.read_entries()) == 1
        assert window.activity.read_entries()[0]["operation"] == "verify"
    finally:
        window.close()
        app.processEvents()


def test_update_action_requires_selected_installed_supported_tool(tmp_path, monkeypatch):
    app, window = _window(tmp_path, monkeypatch)
    monkeypatch.setattr("app.gui.main_window.adapter_for", lambda _os: type("Adapter", (), {"manager_available": lambda _self: True})())
    try:
        window.installer.os_name = "windows"
        window._show_scans([
            ToolScan("kicad", "KiCad", ToolStatus.VERIFIED, version="9.0", executable="kicad-cli"),
            ToolScan("ngspice", "Ngspice", ToolStatus.MISSING),
        ])
        window.update_table.setRowCount(1)
        item = QTableWidgetItem("KiCad")
        item.setData(Qt.ItemDataRole.UserRole, "kicad")
        window.update_table.setItem(0, 0, item)
        window.navigate("Update Manager")
        assert not window.update_action_button.isEnabled()
        window.update_table.selectRow(0)
        app.processEvents()
        assert window.update_action_button.isEnabled()
    finally:
        window.close()
        app.processEvents()


def test_available_winget_package_reaches_confirmation_without_installing(tmp_path, monkeypatch):
    from types import SimpleNamespace

    calls = []
    adapter = SimpleNamespace(
        name="winget",
        manager_available=lambda: True,
        package_available=lambda package: (calls.append(("availability", package)) or (True, "exact package metadata found")),
        install=lambda *args: calls.append(("install", args)),
    )
    monkeypatch.setattr("app.gui.main_window.adapter_for", lambda _os: adapter)
    questions = []

    def decline(parent, title, message):
        questions.append((title, message))
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", decline)
    app, window = _window(tmp_path, monkeypatch)
    try:
        window.installer.os_name = "windows"
        window._show_scans([ToolScan("kicad", "KiCad", ToolStatus.MISSING, message="Not found")])
        window.navigate("Manage Tools")
        window.tool_table.selectRow(0)
        app.processEvents()
        window.install_selected()
        deadline = time.monotonic() + 3
        while not questions and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.01)
        assert calls == [("availability", "KiCad.KiCad")]
        assert questions and questions[0][0] == "Confirm install"
        assert "KiCad.KiCad" in questions[0][1]
        assert not any(call[0] == "install" for call in calls)
    finally:
        window.close()
        app.processEvents()


def test_winget_source_error_is_not_presented_as_package_absence(tmp_path, monkeypatch):
    from types import SimpleNamespace

    adapter = SimpleNamespace(
        name="winget",
        manager_available=lambda: True,
        package_available=lambda package: (False, "winget could not access its configured source; availability is unknown."),
    )
    monkeypatch.setattr("app.gui.main_window.adapter_for", lambda _os: adapter)
    messages = []
    app, window = _window(tmp_path, monkeypatch)
    window._show_info = lambda title, message: messages.append((title, message))
    try:
        window.installer.os_name = "windows"
        window._show_scans([ToolScan("kicad", "KiCad", ToolStatus.MISSING, message="Not found")])
        window.navigate("Manage Tools")
        window.tool_table.selectRow(0)
        app.processEvents()
        window.install_selected()
        deadline = time.monotonic() + 3
        while not messages and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.01)
        assert messages and messages[0][0] == "Package check not confirmed"
        assert "could not be confirmed" in messages[0][1]
        assert "availability is unknown" in messages[0][1]
        assert "No installation was attempted" in messages[0][1]
    finally:
        window.close()
        app.processEvents()


def test_background_scan_shows_progress_and_rejects_overlap(tmp_path, monkeypatch):
    app, window = _window(tmp_path, monkeypatch)
    started = threading.Event()
    release = threading.Event()
    completed = []
    window.show()
    try:
        def background_job():
            started.set()
            release.wait(2)
            return "done"

        assert window._async("Test read-only scan…", background_job, completed.append)
        assert started.wait(1)
        app.processEvents()
        assert window.progress.isVisible()
        assert not window._async("Duplicate request", lambda: "bad", completed.append)
        release.set()
        deadline = time.monotonic() + 3
        while window._active_worker is not None and time.monotonic() < deadline:
            app.processEvents()
            time.sleep(0.01)
        app.processEvents()
        assert completed == ["done"]
        assert not window.progress.isVisible()
    finally:
        release.set()
        window.close()
        app.processEvents()

