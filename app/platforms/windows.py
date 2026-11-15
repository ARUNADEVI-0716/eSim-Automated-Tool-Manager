"""Windows winget integration with fixed, allowlisted argument templates."""
import re
import shutil
from functools import lru_cache

from app.core.tool_registry import TOOLS
from app.models.operation_result import OperationResult
from app.utils.command_runner import run_command


@lru_cache(maxsize=8)
def _winget_can_run(executable: str) -> bool:
    """Probe a resolved winget path once; WindowsApps aliases can be dead stubs."""
    return run_command([executable, "--version"], 3).success


class WindowsAdapter:
    name = "winget"

    @staticmethod
    def _executable() -> str | None:
        executable = shutil.which("winget")
        return executable if executable and _winget_can_run(executable) else None

    def manager_available(self) -> bool:
        return self._executable() is not None

    @staticmethod
    def _allowlisted(package: str) -> bool:
        return package in {
            tool.package_ids.get("windows")
            for tool in TOOLS.values()
            if tool.package_ids.get("windows")
        }

    @staticmethod
    def _reported_exact_id(output: str, package: str) -> bool:
        """Match explicit package identity fields, not localized prose/tables."""
        # Remove terminal styling before checking the stable identifier tokens.
        clean = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", output)
        patterns = (
            r"^\s*Id\s*:\s*(\S+)\s*$",                 # winget show metadata
            r"^\s*PackageIdentifier\s*:\s*(\S+)\s*$", # manifest-style output
            r"^\s*Found\s+package\s+\[([^\]]+)\]",  # search/show banner
        )
        reported = []
        for pattern in patterns:
            reported.extend(re.findall(pattern, clean, re.IGNORECASE | re.MULTILINE))
        if any(value.strip().casefold() == package.casefold() for value in reported):
            return True
        # The CLI can render a source-result row with the package ID but no
        # metadata label. Because the command itself is an exact-ID query to
        # the fixed source, accept only a whole-token ID occurrence.
        escaped = re.escape(package)
        return re.search(rf"(?<![A-Za-z0-9_.-]){escaped}(?![A-Za-z0-9_.-])", clean, re.IGNORECASE) is not None

    @staticmethod
    def _availability_failure(result: OperationResult) -> str:
        """Classify stable winget HRESULTs; leave localized text as diagnostics only."""
        output = f"{result.stdout or ''}\n{result.stderr or ''}"
        codes = {code.upper() for code in re.findall(r"0x[0-9A-Fa-f]{8}", output)}
        if codes & {"0X8A150014", "0X8A150017"}:
            return "The exact package is not present in the configured winget source (winget reported no package/manifest)."
        if codes & {"0X8A15000B", "0X8A15000F", "0X8A150012", "0X8A150015", "0X8A150045", "0X8A15004B"}:
            return "winget could not access or load its configured source; package availability is unknown."
        if "0X8A150019" in codes:
            return "winget reports that this query requires administrator privileges; no elevation was attempted."
        if not result.success:
            detail = result.message or "winget query failed"
            if result.returncode is not None:
                detail += f" (exit code {result.returncode})"
            return f"Could not verify package availability: {detail}. No installation was attempted."
        return "winget returned output that did not explicitly identify the exact package; availability is unknown. No installation was attempted."

    def package_available(self, package: str) -> tuple[bool, str]:
        if not self._allowlisted(package):
            return False, "Package identifier is not allowlisted"
        executable = self._executable()
        if not executable:
            return False, "winget could not be launched; package availability is unknown. No installation was attempted."
        # winget CLI has no documented structured-output option for `show`.
        # Query the approved source and exact ID, then require an explicit ID
        # field/banner. Do not infer availability from exit code alone.
        result = run_command([
            executable, "show", "--id", package, "--exact", "--source", "winget",
            "--accept-source-agreements", "--disable-interactivity",
        ], 60)
        combined = f"{result.stdout or ''}\n{result.stderr or ''}"
        if result.success and self._reported_exact_id(combined, package):
            return True, "Exact package metadata is available from the winget source."
        return False, self._availability_failure(result)

    def install(self, package: str, update: bool = False, timeout: int = 1800) -> OperationResult:
        if not self._allowlisted(package):
            return OperationResult(False, "Package identifier is not allowlisted")
        executable = self._executable()
        if not executable:
            return OperationResult(False, "winget could not be launched; no package operation was attempted.")
        cmd = [executable, "upgrade" if update else "install", "--id", package, "--exact", "--source", "winget", "--accept-package-agreements", "--accept-source-agreements"]
        return run_command(cmd, timeout)

    def check_update(self, package: str) -> tuple[str | None, str]:
        # Winget's human output is localized and does not expose a stable
        # machine-readable available-version interface. Do not parse its table.
        return None, "Update status unavailable (winget does not expose a stable version result to this application)"
