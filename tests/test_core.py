import json, os
from pathlib import Path
from unittest.mock import patch
import pytest
from app.utils.version_utils import extract_version, compare_versions
from app.core.configuration_manager import ConfigurationManager, ConfigurationError
from app.core.tool_detector import ToolDetector, valid_executable
from app.core.installation_manager import InstallationManager
from app.core.dependency_checker import DependencyChecker
from app.core.logging_manager import ActivityLog
from app.models.tool import ToolStatus
from app.models.operation_result import OperationResult
from app.utils.command_runner import run_command
from app.platforms.windows import WindowsAdapter
from app.core.update_manager import UpdateManager

def test_version_parsing_and_comparison():
    assert extract_version("ngspice-42 version 42") == "42"
    assert extract_version("release 9.0.2") == "9.0.2"
    assert extract_version("nothing") is None
    assert compare_versions("9.0.10", "9.0.2") > 0
    assert compare_versions("1.0rc1", "1.0") < 0
    with pytest.raises(ValueError): compare_versions("unknown", "1.0")

def test_configuration_roundtrip_and_corruption(tmp_path):
    manager=ConfigurationManager(tmp_path/"config.json")
    manager.save({"paths":{"kicad":"/tmp/kicad"},"theme":"dark"})
    assert manager.load()["paths"]["kicad"] == "/tmp/kicad"
    manager.path.write_text("{",encoding="utf-8")
    with pytest.raises(ConfigurationError): manager.load()

def test_executable_validation(tmp_path):
    file=tmp_path/"tool"; file.write_text("tool")
    with patch("app.core.tool_detector.os.name","nt"):
        assert valid_executable(str(file))
        assert not valid_executable(str(tmp_path/"absent"))

def test_missing_tool_detection():
    with patch("app.core.tool_detector.shutil.which",return_value=None):
        scan=ToolDetector().scan("kicad")
    assert scan.status == ToolStatus.MISSING

def test_invalid_configured_path():
    scan=ToolDetector({"ngspice":"/definitely/not/a/program"}).scan("ngspice")
    assert scan.status == ToolStatus.CONFIG_ERROR

def test_configured_executable_with_unrecognized_version_output_is_unknown(tmp_path):
    executable = tmp_path / "ngspice.exe"
    executable.write_text("isolated fake executable", encoding="utf-8")
    with patch("app.core.tool_detector.run_command", return_value=OperationResult(True, "ok", stdout="unexpected vendor output")) as run:
        scan = ToolDetector({"ngspice": str(executable)}).scan("ngspice")
    assert scan.status == ToolStatus.UNKNOWN
    assert scan.executable == str(executable)
    assert "no version could be parsed" in scan.message
    run.assert_called_once_with([str(executable), "--version"], 15)

def test_windows_per_user_kicad_install_is_found_and_cli_version_is_reported(tmp_path, monkeypatch):
    root = tmp_path / "RoamingLikeLocal" / "Programs" / "KiCad"
    bin_dir = root / "future-release" / "bin"
    bin_dir.mkdir(parents=True)
    app_exe = bin_dir / "kicad.exe"
    cli_exe = bin_dir / "kicad-cli.exe"
    app_exe.write_bytes(b"fixture executable")
    cli_exe.write_bytes(b"fixture cli")
    monkeypatch.setenv("LOCALAPPDATA", str(root.parent.parent))
    monkeypatch.delenv("ProgramFiles", raising=False)
    monkeypatch.delenv("ProgramFiles(x86)", raising=False)
    monkeypatch.setattr("app.core.tool_detector.os.name", "nt")
    monkeypatch.setattr("app.core.tool_detector.shutil.which", lambda _name: None)
    with patch("app.core.tool_detector.run_command", return_value=OperationResult(True, "ok", stdout="10.0.8\n")) as run:
        scan = ToolDetector().scan("kicad")
    assert scan.status == ToolStatus.VERIFIED
    assert scan.version == "10.0.8"
    assert scan.executable == str(app_exe)
    run.assert_called_once_with([str(cli_exe), "version"], 15)

def test_windows_system_wide_kicad_install_reads_version_resource_when_cli_missing(tmp_path, monkeypatch):
    root = tmp_path / "Program Files" / "KiCad" / "10.0" / "bin"
    root.mkdir(parents=True)
    app_exe = root / "kicad.exe"
    app_exe.write_bytes(b"fixture executable")
    monkeypatch.setenv("ProgramFiles", str(tmp_path / "Program Files"))
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.delenv("ProgramFiles(x86)", raising=False)
    monkeypatch.setattr("app.core.tool_detector.os.name", "nt")
    monkeypatch.setattr("app.core.tool_detector.shutil.which", lambda _name: None)
    with patch("app.core.tool_detector._windows_file_version", return_value="10.0.8") as version_resource, \
         patch("app.core.tool_detector.run_command") as run:
        scan = ToolDetector().scan("kicad")
    assert scan.status == ToolStatus.VERIFIED
    assert scan.version == "10.0.8"
    assert scan.executable == str(app_exe)
    version_resource.assert_called_once_with(str(app_exe))
    run.assert_not_called()

def test_windows_configured_kicad_gui_path_uses_adjacent_cli(tmp_path):
    bin_dir = tmp_path / "custom" / "bin"
    bin_dir.mkdir(parents=True)
    app_exe = bin_dir / "kicad.exe"
    cli_exe = bin_dir / "kicad-cli.exe"
    app_exe.write_bytes(b"fixture executable")
    cli_exe.write_bytes(b"fixture cli")
    with patch("app.core.tool_detector.os.name", "nt"), \
         patch("app.core.tool_detector.run_command", return_value=OperationResult(True, "ok", stdout="Version 10.0.8")) as run:
        scan = ToolDetector({"kicad": str(app_exe)}).scan("kicad")
    assert scan.status == ToolStatus.VERIFIED and scan.version == "10.0.8"
    assert scan.executable == str(app_exe)
    run.assert_called_once_with([str(cli_exe), "version"], 15)

def test_post_install_verification_uses_standard_kicad_discovery(tmp_path, monkeypatch):
    from app.models.tool import ToolScan
    from types import SimpleNamespace

    bin_dir = tmp_path / "LocalApp" / "Programs" / "KiCad" / "next" / "bin"
    app_exe = bin_dir / "kicad.exe"
    cli_exe = bin_dir / "kicad-cli.exe"
    monkeypatch.setenv("LOCALAPPDATA", str(bin_dir.parents[3]))
    monkeypatch.delenv("ProgramFiles", raising=False)
    monkeypatch.delenv("ProgramFiles(x86)", raising=False)
    monkeypatch.setattr("app.core.tool_detector.os.name", "nt")
    monkeypatch.setattr("app.core.tool_detector.shutil.which", lambda _name: None)
    detector = ToolDetector()
    log = ActivityLog(tmp_path / "activity.log")

    def mock_install(_package, _update):
        bin_dir.mkdir(parents=True)
        app_exe.write_bytes(b"fixture executable")
        cli_exe.write_bytes(b"fixture cli")
        return OperationResult(True, "Package operation completed")

    adapter = SimpleNamespace(name="winget", manager_available=lambda: True,
                              package_available=lambda package: (package == "KiCad.KiCad", "exact package available"),
                              install=mock_install)
    with patch("app.core.installation_manager.adapter_for", return_value=adapter), \
         patch("app.core.tool_detector.run_command", return_value=OperationResult(True, "ok", stdout="10.0.8")) as version_run:
        result = InstallationManager(detector, log, os_name="windows").install("kicad", confirmed=True)
    assert result.success
    assert version_run.call_count == 1
    assert version_run.call_args.args[0] == [str(cli_exe), "version"]
    assert log.read_entries()[0]["status"] == "success"

def test_install_commands_allowlist_and_confirmation(tmp_path):
    log=ActivityLog(tmp_path/"log")
    detector=ToolDetector()
    manager=InstallationManager(detector,log,os_name="windows")
    assert manager.command_preview("kicad")[0] == "winget"
    with patch("app.core.installation_manager.adapter_for") as adapter:
        result=manager.install("kicad",confirmed=False)
        assert not result.success and "Confirmation" in result.message

def test_installer_verifies_and_logs(tmp_path):
    log=ActivityLog(tmp_path/"log")
    class Detector:
        def scan(self,key):
            from app.models.tool import ToolScan, ToolStatus
            return ToolScan(key,"KiCad",ToolStatus.VERIFIED,version="9.0.0",executable="kicad-cli",message="ok")
    manager=InstallationManager(Detector(),log,os_name="windows")
    with patch("app.core.installation_manager.adapter_for") as mock_adapter:
        mock_adapter.return_value.manager_available.return_value=True
        mock_adapter.return_value.package_available.return_value=(True,"available")
        mock_adapter.return_value.install.return_value=OperationResult(True,"done")
        assert manager.install("kicad",confirmed=True).success
    assert "install" in "\n".join(log.read())

def test_dependency_export(tmp_path):
    from app.models.tool import ToolScan, ToolStatus
    path=tmp_path/"report.json"; scan=ToolScan("kicad","KiCad",ToolStatus.MISSING,message="absent")
    DependencyChecker.export([scan],path)
    assert json.loads(path.read_text())[0]["status"] == "Missing"

def test_logging(tmp_path):
    log=ActivityLog(tmp_path/"events.log"); log.record("scan","KiCad","ok","verified")
    assert "verified" in log.read()[0]
    log.clear(); assert log.read() == []

def test_command_runner_failure_modes():
    with patch("app.utils.command_runner.subprocess.run",side_effect=FileNotFoundError):
        assert "not found" in run_command(["missing"]).message
    with patch("app.utils.command_runner.subprocess.run",side_effect=__import__("subprocess").TimeoutExpired("tool",1)):
        assert "timed out" in run_command(["tool"]).message
    class Failed: returncode=7; stdout=""; stderr="denied"
    with patch("app.utils.command_runner.subprocess.run",return_value=Failed()):
        result=run_command(["tool"])
        assert not result.success and result.returncode == 7

def test_command_runner_uses_safe_subprocess_flags_and_replacement_decoding():
    class Completed:
        returncode=0
        stdout="Id: KiCad.KiCad�"
        stderr=""
    with patch("app.utils.command_runner.subprocess.run",return_value=Completed()) as run:
        result=run_command(["winget.exe", "show", "--id", "KiCad.KiCad", "--exact"])
    assert result.success and "KiCad.KiCad" in result.stdout
    assert run.call_args.kwargs["shell"] is False
    assert run.call_args.kwargs["errors"] == "replace"

def test_unsupported_package_identifier_is_rejected():
    result=WindowsAdapter().install("unregistered.package")
    assert not result.success and "allowlisted" in result.message

def test_unavailable_update_is_explicit():
    class Detector:
        def scan(self,key):
            from app.models.tool import ToolScan, ToolStatus
            return ToolScan(key,"KiCad",ToolStatus.VERIFIED,version="9.0.0",executable="kicad-cli")
    manager=UpdateManager(Detector(),os_name="unsupported")
    assert "unavailable" in manager.check("kicad")["status"].lower()
