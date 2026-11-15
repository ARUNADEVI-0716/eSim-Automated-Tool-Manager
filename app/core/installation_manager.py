"""User-confirmed package operations; no privilege escalation or shell use."""
from app.core.tool_registry import TOOLS
from app.platforms import current_platform
from app.platforms.windows import WindowsAdapter
from app.platforms.linux import LinuxAdapter
from app.models.operation_result import OperationResult

def adapter_for(os_name: str | None = None):
    os_name = os_name or current_platform()
    return WindowsAdapter() if os_name == "windows" else LinuxAdapter() if os_name == "linux" else None

class InstallationManager:
    def __init__(self, detector, activity_log, os_name: str | None = None):
        self.detector, self.log, self.os_name = detector, activity_log, os_name or current_platform()
    @property
    def adapter_name(self) -> str:
        adapter = adapter_for(self.os_name)
        return adapter.name if adapter else "unsupported"
    def command_preview(self, key: str, update: bool = False) -> list[str] | None:
        adapter = adapter_for(self.os_name); tool = TOOLS[key]
        package = tool.package_ids.get(self.os_name)
        if not adapter or not package: return None
        if self.os_name == "windows": return ["winget", "upgrade" if update else "install", "--id", package, "--exact", "--source", "winget", "--accept-package-agreements", "--accept-source-agreements"]
        return ["apt-get", "install", "-y", *( ["--only-upgrade"] if update else []), package]
    def install(self, key: str, confirmed: bool = False, update: bool = False) -> OperationResult:
        tool = TOOLS[key]; before = self.detector.scan(key)
        if not confirmed: return OperationResult(False, "Confirmation is required before installing or updating software")
        if update and not before.executable: return OperationResult(False, "Cannot update a tool that is not detected as installed")
        adapter = adapter_for(self.os_name); package = tool.package_ids.get(self.os_name)
        if not adapter or not package:
            result = OperationResult(False, f"Automatic installation is unsupported on {self.os_name}. Use the official download page: {tool.official_url}")
        elif not adapter.manager_available(): result = OperationResult(False, f"{adapter.name} is unavailable; install manually: {tool.official_url}")
        else:
            available, availability_message = adapter.package_available(package)
            if not available:
                result = OperationResult(False, f"Cannot proceed: {availability_message}. Manual download: {tool.official_url}")
            elif self.os_name == "linux" and not adapter.has_install_permission():
                result = OperationResult(False, "apt requires administrator privileges. The application will not elevate or request a password; use your normal Ubuntu software administration workflow.")
            else:
                result = adapter.install(package, update)
        after = self.detector.scan(key)
        verified = after.status.value == "Installed and verified"
        if result.success and not verified: result = OperationResult(False, "Package manager finished, but the tool could not be verified. Check its installation and executable path.", result.returncode, result.stdout, result.stderr)
        self.log.record("update" if update else "install", tool.name, "success" if result.success else "failed", result.message)
        return result
