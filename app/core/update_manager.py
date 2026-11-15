"""Update status uses package manager only where an honest signal is available."""
from app.core.installation_manager import adapter_for
from app.core.tool_registry import TOOLS
from app.platforms import current_platform

class UpdateManager:
    def __init__(self, detector, os_name=None): self.detector, self.os_name = detector, os_name
    def check(self, key: str) -> dict:
        scan = self.detector.scan(key)
        adapter = adapter_for(self.os_name)
        if not scan.version: return {"current": None, "available": None, "status": "Update status unavailable (installed version not verified)"}
        if not adapter: return {"current": scan.version, "available": None, "status": "Update status unavailable (unsupported platform)"}
        if not adapter.manager_available(): return {"current": scan.version, "available": None, "status": f"Update status unavailable ({adapter.name} is unavailable)"}
        package = TOOLS[key].package_ids.get(self.os_name or current_platform())
        if not package: return {"current": scan.version, "available": None, "status": "Update status unavailable (no package-manager identity is configured)"}
        available, message = adapter.check_update(package)
        if available is None: return {"current": scan.version, "available": None, "status": message}
        comparator = getattr(adapter, "compare_versions", None)
        if comparator:
            cmp = comparator(available, scan.version)
        else:
            try:
                from app.utils.version_utils import compare_versions
                cmp = compare_versions(available, scan.version)
            except ValueError:
                cmp = None
        if cmp is None:
            return {"current": scan.version, "available": available, "status": f"Update status unavailable: could not compare versions. {message}"}
        if cmp > 0:
            status = f"Update available. {message}"
            display_available = available
        elif cmp == 0:
            status = f"Up to date. {message}"
            display_available = available
        else:
            status = f"No newer package candidate found. {message}"
            display_available = available
        return {"current": scan.version, "available": display_available, "status": status}
