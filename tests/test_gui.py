import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.gui.main_window import MainWindow


def test_seven_screen_navigation_theme_and_log_filter(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    try:
        assert window.pages.count() == 7
        names = [window.nav.item(i).data(256) for i in range(window.nav.count())]
        assert names == ["Dashboard", "Manage Tools", "Dependency Checker", "Update Manager", "Settings", "Activity Logs", "About"]
        assert "#111827" in window.styleSheet()
        assert "QPushButton#Primary:disabled" in window.styleSheet()

        for index, name in enumerate(names):
            window.nav.setCurrentRow(index)
            assert window.pages.currentIndex() == index
            assert window.page_widgets[name] is not None

        window.theme_selector.setCurrentIndex(1)
        assert "#f3f6fb" in window.styleSheet()
        assert window.config.data["theme"] == "light"
        assert "light" == window.config.load()["theme"]
        for width, height in ((900, 620), (1366, 768), (1920, 1080)):
            window.resize(width, height)
            app.processEvents()
            assert (window.width(), window.height()) == (width, height)

        window.activity.record("update", "KiCad", "failed", "package source unavailable")
        window.refresh_logs()
        assert window.log_table.rowCount() == 2  # Includes the persisted theme change.
        assert not window.windowIcon().isNull()
        window.log_filter.setText("KiCad")
        assert window.log_table.rowCount() == 1
        window.log_filter.setText("no match")
        assert window.log_table.rowCount() == 0

        window.pool.waitForDone(5000)
        app.processEvents()
        assert window.tool_table.rowCount() == 2
        assert window.dep_table.rowCount() == 2
        assert window.last_scan_at
        assert "Last scan:" in window.busy_label.text()
    finally:
        window.close()
        app.processEvents()
