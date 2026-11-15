"""Inspect PATH safely and manage reversible, user-scoped PATH entries."""
from __future__ import annotations

import os
from pathlib import Path


def _normalized(path: str) -> str:
    return os.path.normcase(os.path.normpath(os.path.expandvars(os.path.expanduser(path.strip().strip('"')))))


class EnvironmentManager:
    r"""Read PATH and update only HKCU\Environment on explicit Windows consent."""

    def __init__(self, registry=None, platform: str | None = None):
        self.platform = platform or ("windows" if os.name == "nt" else "linux" if os.name == "posix" else os.name)
        self._registry = registry

    def path_entries(self, path_value: str | None = None) -> list[dict[str, str | bool]]:
        value = os.environ.get("PATH", "") if path_value is None else path_value
        rows = []
        seen = set()
        for entry in value.split(os.pathsep):
            if not entry.strip():
                continue
            expanded = os.path.expandvars(os.path.expanduser(entry.strip().strip('"')))
            normalized = _normalized(entry)
            exists = Path(expanded).is_dir()
            duplicate = normalized in seen
            seen.add(normalized)
            rows.append({"path": expanded, "exists": exists, "duplicate": duplicate})
        return rows

    @staticmethod
    def validate_directory(directory: str) -> Path:
        candidate = Path(os.path.expandvars(os.path.expanduser(directory.strip().strip('"'))))
        if not candidate.exists() or not candidate.is_dir():
            raise ValueError(f"PATH entry must be an existing directory: {candidate}")
        return candidate.resolve()

    def add_user_path(self, directory: str, *, confirmed: bool = False) -> str:
        """Append a validated directory to the current user's Windows PATH.

        This never writes the system PATH. Callers must obtain confirmation at
        action time. Existing entries and unrelated values are preserved.
        """
        if not confirmed:
            raise PermissionError("Confirmation is required to change the current user's PATH")
        if self.platform != "windows":
            raise NotImplementedError("Persistent user PATH editing is supported only on Windows; use app-scoped PATH settings on Linux")
        candidate = self.validate_directory(directory)
        registry = self._registry
        if registry is None:
            import winreg as registry  # type: ignore[no-redef]
        key_path = r"Environment"
        with registry.OpenKey(registry.HKEY_CURRENT_USER, key_path, 0, registry.KEY_READ | registry.KEY_WRITE) as key:
            try:
                current, value_type = registry.QueryValueEx(key, "Path")
            except FileNotFoundError:
                current, value_type = "", registry.REG_EXPAND_SZ
            entries = [item for item in current.split(";") if item.strip()]
            if any(_normalized(item) == _normalized(str(candidate)) for item in entries):
                return "Directory is already in the current user's PATH"
            updated = ";".join([*entries, str(candidate)])
            registry.SetValueEx(key, "Path", 0, value_type, updated)
        self._notify_windows_environment_change()
        os.environ["PATH"] = os.pathsep.join([os.environ.get("PATH", ""), str(candidate)]).strip(os.pathsep)
        return f"Added {candidate} to the current user's PATH"

    def remove_user_path(self, directory: str, *, confirmed: bool = False) -> str:
        """Remove only the selected exact user PATH entry, preserving other edits."""
        if not confirmed:
            raise PermissionError("Confirmation is required to change the current user's PATH")
        if self.platform != "windows":
            raise NotImplementedError("Persistent user PATH rollback is supported only on Windows")
        if not directory.strip():
            raise ValueError("Select a PATH directory to remove")
        # Removal remains possible after a managed directory is deleted or moved.
        candidate = Path(os.path.expandvars(os.path.expanduser(directory.strip().strip('"')))).resolve()
        registry = self._registry
        if registry is None:
            import winreg as registry  # type: ignore[no-redef]
        with registry.OpenKey(registry.HKEY_CURRENT_USER, r"Environment", 0, registry.KEY_READ | registry.KEY_WRITE) as key:
            try:
                current, value_type = registry.QueryValueEx(key, "Path")
            except FileNotFoundError:
                return "The directory is already absent from the current user's PATH"
            entries = current.split(";")
            retained = [item for item in entries if _normalized(item) != _normalized(str(candidate))]
            if len(retained) == len(entries):
                return "The directory is already absent from the current user's PATH"
            registry.SetValueEx(key, "Path", 0, value_type, ";".join(retained))
        self._notify_windows_environment_change()
        current_process = os.environ.get("PATH", "")
        os.environ["PATH"] = os.pathsep.join(item for item in current_process.split(os.pathsep) if _normalized(item) != _normalized(str(candidate)))
        return f"Removed {candidate} from the current user's PATH"

    @staticmethod
    def _notify_windows_environment_change() -> None:
        # Broadcast the standard environment-change notification without elevation.
        import ctypes
        from ctypes import wintypes

        HWND_BROADCAST = 0xFFFF
        WM_SETTINGCHANGE = 0x001A
        SMTO_ABORTIFHUNG = 0x0002
        result = wintypes.DWORD()
        send_message = ctypes.windll.user32.SendMessageTimeoutW
        send_message.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPCWSTR,
                                 wintypes.UINT, wintypes.UINT, ctypes.POINTER(wintypes.DWORD)]
        send_message.restype = wintypes.LPARAM
        try:
            send_message(
            HWND_BROADCAST, WM_SETTINGCHANGE, 0, "Environment",
            SMTO_ABORTIFHUNG, 5000, ctypes.byref(result),
            )
        except (AttributeError, OSError):
            # The registry remains authoritative; a new process will read it.
            pass
