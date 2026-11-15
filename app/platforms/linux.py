"""Ubuntu apt integration."""
import os, re, shutil
from app.utils.command_runner import run_command
from app.models.operation_result import OperationResult
from app.core.tool_registry import TOOLS

class LinuxAdapter:
    name = "apt"
    def manager_available(self) -> bool: return shutil.which("apt") is not None and shutil.which("apt-get") is not None
    def package_available(self, package: str) -> tuple[bool, str]:
        allowed = {tool.package_ids.get("linux") for tool in TOOLS.values()}
        if package not in allowed: return False, "Package identifier is not allowlisted"
        if not self.manager_available(): return False, "apt is unavailable"
        result = run_command(["apt-cache", "show", package], 30)
        found = any(line.strip().lower() == f"package: {package}".lower() for line in result.stdout.splitlines())
        if not result.success or not found:
            return False, "Package is not present in the local apt package lists; refresh them using your normal system package manager"
        return True, "Package metadata is available in the local apt package lists"
    @staticmethod
    def has_install_permission() -> bool:
        return hasattr(os, "geteuid") and os.geteuid() == 0
    def install(self, package: str, update: bool = False, timeout: int = 1800) -> OperationResult:
        allowed = {tool.package_ids.get("linux") for tool in TOOLS.values()}
        if package not in allowed: return OperationResult(False, "Package identifier is not allowlisted")
        verb = "--only-upgrade" if update else ""
        # No sudo is invoked; apt reports clearly if the user lacks privileges.
        args = ["apt-get", "install", "-y"] + ([verb] if verb else []) + [package]
        return run_command(args, timeout)
    def check_update(self, package: str) -> tuple[str | None, str]:
        if not self.manager_available(): return None, "Update status unavailable: apt is not installed"
        result = run_command(["apt-cache", "policy", package], 30)
        if not result.success:
            return None, "Update status unavailable: apt-cache could not query its local package lists"
        candidate = re.search(r"^\s*Candidate:\s*(\S+)", result.stdout, re.MULTILINE)
        if not candidate or candidate.group(1) == "(none)":
            return None, "Update status unavailable: no candidate version is present in the local apt package lists"
        return candidate.group(1), "Candidate version comes from local apt package lists, which may be stale"
    @staticmethod
    def compare_versions(left: str, right: str) -> int | None:
        """Compare Debian versions with dpkg's native ordering semantics."""
        if not shutil.which("dpkg"):
            return None
        for operator, relation in (("gt", 1), ("lt", -1)):
            result = run_command(["dpkg", "--compare-versions", left, operator, right], 15)
            if result.success:
                return relation
        equal = run_command(["dpkg", "--compare-versions", left, "eq", right], 15)
        return 0 if equal.success else None
