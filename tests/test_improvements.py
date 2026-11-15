import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.core.configuration_manager import ConfigurationManager
from app.core.environment_manager import EnvironmentManager
from app.core.installation_manager import InstallationManager
from app.core.logging_manager import ActivityLog
from app.core.update_manager import UpdateManager
from app.models.operation_result import OperationResult
from app.models.tool import ToolScan, ToolStatus
from app.platforms.linux import LinuxAdapter
from app.platforms.windows import WindowsAdapter


def test_path_inspection_reports_missing_and_duplicate_without_modifying_path(tmp_path):
    existing = tmp_path / "bin"
    existing.mkdir()
    missing = tmp_path / "gone"
    value = os.pathsep.join([str(existing), str(missing), str(existing)])
    rows = EnvironmentManager(platform="linux").path_entries(value)
    assert rows == [
        {"path": str(existing), "exists": True, "duplicate": False},
        {"path": str(missing), "exists": False, "duplicate": False},
        {"path": str(existing), "exists": True, "duplicate": True},
    ]


def test_path_directory_validation_requires_existing_directory(tmp_path):
    folder = tmp_path / "bin"
    folder.mkdir()
    assert EnvironmentManager.validate_directory(str(folder)) == folder.resolve()
    with pytest.raises(ValueError, match="existing directory"):
        EnvironmentManager.validate_directory(str(tmp_path / "missing"))


class FakeRegistry:
    HKEY_CURRENT_USER = "HKCU"
    KEY_READ = 1
    KEY_WRITE = 2
    REG_EXPAND_SZ = 3

    def __init__(self, value="C:\\Windows\\System32", value_type=3):
        self.value = value
        self.value_type = value_type
        self.key = SimpleNamespace()

    def OpenKey(self, *args):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def QueryValueEx(self, key, name):
        if self.value is None:
            raise FileNotFoundError
        return self.value, self.value_type

    def SetValueEx(self, key, name, reserved, value_type, value):
        self.value = value
        self.value_type = value_type


def test_user_path_add_and_undo_preserves_unrelated_entries(tmp_path, monkeypatch):
    folder = tmp_path / "toolbin"
    folder.mkdir()
    registry = FakeRegistry()
    monkeypatch.setattr(EnvironmentManager, "_notify_windows_environment_change", staticmethod(lambda: None))
    monkeypatch.setenv("PATH", "C:\\Windows\\System32")
    manager = EnvironmentManager(registry=registry, platform="windows")
    with pytest.raises(PermissionError, match="Confirmation"):
        manager.add_user_path(str(folder))
    assert "Added" in manager.add_user_path(str(folder), confirmed=True)
    assert registry.value.endswith(";" + str(folder.resolve()))
    # Simulate another application appending a value after our change.
    registry.value += ";C:\\Other\\App"
    folder.rmdir()
    assert "Removed" in manager.remove_user_path(str(folder), confirmed=True)
    assert registry.value == "C:\\Windows\\System32;C:\\Other\\App"


def test_application_and_user_path_settings_roundtrip(tmp_path):
    config = ConfigurationManager(tmp_path / "settings.json")
    config.save({"paths": {}, "application_path_entries": ["C:/eda/bin"], "managed_user_path_entries": ["C:/eda/bin"], "theme": "light"})
    loaded = ConfigurationManager(tmp_path / "settings.json").load()
    assert loaded["application_path_entries"] == ["C:/eda/bin"]
    assert loaded["managed_user_path_entries"] == ["C:/eda/bin"]
    assert loaded["theme"] == "light"


def test_winget_package_availability_uses_read_only_exact_metadata_query():
    adapter = WindowsAdapter()
    with patch.object(adapter, "_executable", return_value="C:/WindowsApps/winget.exe"), patch("app.platforms.windows.run_command", return_value=OperationResult(True, "ok", stdout="Id: KiCad.KiCad\n")) as run:
        assert adapter.package_available("KiCad.KiCad")[0]
    args = run.call_args.args[0]
    assert args[:5] == ["C:/WindowsApps/winget.exe", "show", "--id", "KiCad.KiCad", "--exact"]
    assert "--source" in args and "winget" in args


def test_winget_execution_alias_is_not_available_when_it_cannot_start():
    adapter = WindowsAdapter()
    with patch("app.platforms.windows.shutil.which", return_value="C:/WindowsApps/winget.exe"), \
         patch("app.platforms.windows._winget_can_run", return_value=False) as run:
        assert not adapter.manager_available()
    run.assert_called_once_with("C:/WindowsApps/winget.exe")


def test_winget_metadata_must_report_the_exact_allowlisted_id():
    adapter = WindowsAdapter()
    with patch.object(adapter, "_executable", return_value="winget.exe"), \
         patch("app.platforms.windows.run_command", return_value=OperationResult(True, "ok", stdout="A successful but unrelated response\n")):
        available, message = adapter.package_available("KiCad.KiCad")
    assert not available
    assert "availability is unknown" in message


@pytest.mark.parametrize("output", [
    "Name: KiCad\nId: KiCad.KiCad\nVersion: 10.0.8\n",
    "\x1b[32mId:\x1b[0m KiCad.KiCad\r\nVersion: 10.0.8\r\n",
    "Found package [KiCad.KiCad]\nVersion: 10.0.8\n",
    "PackageIdentifier: KiCad.KiCad\n",
    "Localized metadata\nId : kicad.kicad\n",
])
def test_winget_package_identity_output_variations_are_accepted(output):
    adapter = WindowsAdapter()
    with patch.object(adapter, "_executable", return_value="C:/Apps/winget.exe"), \
         patch("app.platforms.windows.run_command", return_value=OperationResult(True, "ok", stdout=output)):
        assert adapter.package_available("KiCad.KiCad")[0]


def test_winget_unrelated_id_is_not_accepted():
    adapter = WindowsAdapter()
    with patch.object(adapter, "_executable", return_value="winget.exe"), \
         patch("app.platforms.windows.run_command", return_value=OperationResult(True, "ok", stdout="Id: KiCad.KiCad.Fork\n")):
        available, _ = adapter.package_available("KiCad.KiCad")
    assert not available


@pytest.mark.parametrize(("returncode", "output", "expected"), [
    (1, "Error: 0x8A150014", "not present"),
    (1, "Error: 0x8A150045", "configured source"),
    (1, "Error: 0x8A150019", "administrator privileges"),
    (7, "unexpected localized error", "exit code 7"),
])
def test_winget_failures_are_not_misreported_as_package_not_found(returncode, output, expected):
    adapter = WindowsAdapter()
    with patch.object(adapter, "_executable", return_value="winget.exe"), \
         patch("app.platforms.windows.run_command", return_value=OperationResult(False, "Command failed", returncode, "", output)):
        available, message = adapter.package_available("KiCad.KiCad")
    assert not available
    assert expected in message


def test_winget_unlaunchable_command_is_unknown_not_package_missing():
    adapter = WindowsAdapter()
    with patch.object(adapter, "_executable", return_value=None):
        available, message = adapter.package_available("KiCad.KiCad")
    assert not available
    assert "could not be launched" in message
    assert "unknown" in message


def test_windows_rejects_linux_package_id():
    adapter = WindowsAdapter()
    with patch("app.platforms.windows.run_command") as run:
        result = adapter.install("ngspice")
    assert not result.success and "allowlisted" in result.message
    run.assert_not_called()


def test_unavailable_winget_package_does_not_install(tmp_path):
    detector = SimpleNamespace(scan=lambda key: ToolScan(key, "KiCad", ToolStatus.MISSING))
    log = ActivityLog(tmp_path / "activity.log")
    adapter = SimpleNamespace(name="winget", manager_available=lambda: True,
                              package_available=lambda package: (False, "package not found"),
                              install=lambda *args: pytest.fail("install must not run"))
    with patch("app.core.installation_manager.adapter_for", return_value=adapter):
        result = InstallationManager(detector, log, os_name="windows").install("kicad", confirmed=True)
    assert not result.success
    assert "package not found" in result.message


def test_linux_package_availability_requires_exact_package_stanza():
    adapter = LinuxAdapter()
    with patch.object(adapter, "manager_available", return_value=True), patch("app.platforms.linux.run_command", return_value=OperationResult(True, "ok", stdout="Package: ngspice\nVersion: 1.0\n")) as run:
        assert adapter.package_available("ngspice")[0]
    assert run.call_args.args[0] == ["apt-cache", "show", "ngspice"]

    with patch.object(adapter, "manager_available", return_value=True), patch("app.platforms.linux.run_command", return_value=OperationResult(True, "ok", stdout="")):
        available, message = adapter.package_available("ngspice")
    assert not available and "not present" in message


def test_linux_update_candidate_comes_from_apt_cache_and_compares_with_dpkg():
    adapter = LinuxAdapter()
    policy = OperationResult(True, "ok", stdout="ngspice:\n  Installed: 42-1\n  Candidate: 42-2\n")
    with patch.object(adapter, "manager_available", return_value=True), patch("app.platforms.linux.run_command", return_value=policy) as run:
        candidate, message = adapter.check_update("ngspice")
    assert candidate == "42-2" and "may be stale" in message
    assert run.call_args.args[0] == ["apt-cache", "policy", "ngspice"]

    def compare(args, timeout):
        return OperationResult(args[3] == "gt", "compared")
    with patch("app.platforms.linux.shutil.which", return_value="dpkg"), patch("app.platforms.linux.run_command", side_effect=compare):
        assert adapter.compare_versions("42-2", "42-1") == 1


def test_linux_permission_failure_is_reported_without_running_apt(tmp_path):
    scans = [ToolScan("kicad", "KiCad", ToolStatus.MISSING)]
    detector = SimpleNamespace(scan=lambda key: scans[0])
    log = ActivityLog(tmp_path / "activity.log")
    adapter = SimpleNamespace(name="apt", manager_available=lambda: True,
                              package_available=lambda package: (True, "available"),
                              has_install_permission=lambda: False,
                              install=lambda *args: pytest.fail("package operation must not run"))
    with patch("app.core.installation_manager.adapter_for", return_value=adapter):
        result = InstallationManager(detector, log, os_name="linux").install("kicad", confirmed=True)
    assert not result.success
    assert "will not elevate" in result.message


def test_update_operation_history_is_persistent_and_structured(tmp_path):
    log = ActivityLog(tmp_path / "activity.log")
    log.record("update", "KiCad", "failed", "package manager unavailable")
    entry = log.read_entries()[0]
    assert entry["operation"] == "update"
    assert entry["tool"] == "KiCad"
    assert entry["status"] == "failed"
    assert "unavailable" in entry["message"]


def test_unknown_windows_update_source_stays_unknown():
    detector = SimpleNamespace(scan=lambda key: ToolScan(key, "KiCad", ToolStatus.VERIFIED, version="9.0.1", executable="kicad-cli"))
    adapter = SimpleNamespace(manager_available=lambda: True,
                              check_update=lambda package: (None, "Update status unavailable (no stable source)"))
    with patch("app.core.update_manager.adapter_for", return_value=adapter):
        result = UpdateManager(detector, os_name="windows").check("kicad")
    assert result["available"] is None
    assert "unavailable" in result["status"].lower()


def test_update_manager_distinguishes_unsupported_platform_from_unknown_source():
    detector = SimpleNamespace(scan=lambda key: ToolScan(key, "KiCad", ToolStatus.VERIFIED, version="9.0.1", executable="kicad-cli"))
    result = UpdateManager(detector, os_name="plan9").check("kicad")
    assert result["available"] is None
    assert "unsupported platform" in result["status"].lower()


@pytest.mark.parametrize(("candidate", "comparison", "expected"), [
    ("9.1.0", 1, "Update available"),
    ("9.0.1", 0, "Up to date"),
    ("9.0.0", -1, "No newer package candidate"),
])
def test_update_manager_reports_only_comparable_candidate_states(candidate, comparison, expected):
    detector = SimpleNamespace(scan=lambda key: ToolScan(key, "KiCad", ToolStatus.VERIFIED, version="9.0.1", executable="kicad-cli"))
    adapter = SimpleNamespace(manager_available=lambda: True,
                              check_update=lambda package: (candidate, "candidate checked"),
                              compare_versions=lambda left, right: comparison)
    with patch("app.core.update_manager.adapter_for", return_value=adapter):
        result = UpdateManager(detector, os_name="windows").check("kicad")
    assert expected in result["status"]
