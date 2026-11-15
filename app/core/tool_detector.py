"""Discover executable paths and retrieve versions from installed tools."""
import ctypes
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from ctypes import wintypes

from app.core.tool_registry import TOOLS
from app.models.operation_result import OperationResult
from app.models.tool import ToolScan, ToolStatus
from app.utils.command_runner import run_command
from app.utils.version_utils import extract_version


def valid_executable(path: str) -> bool:
    candidate = Path(path).expanduser()
    return candidate.is_file() and (os.name == "nt" or os.access(candidate, os.X_OK))


def _version_path_key(path: Path) -> tuple:
    """Sort versioned install folders numerically, with unknown names last."""
    return tuple((1, int(part)) if part.isdigit() else (0, part.casefold())
                 for part in re.split(r"(\d+)", path.parent.parent.name))


def _windows_file_version(path: str) -> str | None:
    """Read a PE executable's embedded file version without launching its GUI."""
    if os.name != "nt":
        return None

    class FixedFileInfo(ctypes.Structure):
        _fields_ = [(name, wintypes.DWORD) for name in (
            "dwSignature", "dwStrucVersion", "dwFileVersionMS", "dwFileVersionLS",
            "dwProductVersionMS", "dwProductVersionLS", "dwFileFlagsMask",
            "dwFileFlags", "dwFileOS", "dwFileType", "dwFileSubtype",
            "dwFileDateMS", "dwFileDateLS",
        )]

    try:
        version_api = ctypes.WinDLL("version", use_last_error=True)
        version_api.GetFileVersionInfoSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
        version_api.GetFileVersionInfoSizeW.restype = wintypes.DWORD
        version_api.GetFileVersionInfoW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
        version_api.GetFileVersionInfoW.restype = wintypes.BOOL
        version_api.VerQueryValueW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR,
                                               ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT)]
        version_api.VerQueryValueW.restype = wintypes.BOOL
        handle = wintypes.DWORD()
        size = version_api.GetFileVersionInfoSizeW(path, ctypes.byref(handle))
        if not size:
            return None
        data = ctypes.create_string_buffer(size)
        if not version_api.GetFileVersionInfoW(path, 0, size, data):
            return None
        pointer = ctypes.c_void_p()
        length = wintypes.UINT()
        if not version_api.VerQueryValueW(data, "\\", ctypes.byref(pointer), ctypes.byref(length)):
            return None
        info = ctypes.cast(pointer, ctypes.POINTER(FixedFileInfo)).contents
        if info.dwSignature != 0xFEEF04BD:
            return None
        ms, ls = info.dwProductVersionMS, info.dwProductVersionLS
        parts = [ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF]
        while len(parts) > 3 and parts[-1] == 0:
            parts.pop()
        return ".".join(str(part) for part in parts)
    except (AttributeError, OSError, TypeError, ValueError):
        return None


class ToolDetector:
    def __init__(self, configured_paths: dict | None = None):
        self.configured_paths = configured_paths or {}

    @staticmethod
    def _windows_kicad_paths() -> list[str]:
        """Find standard per-user and machine KiCad trees, newest first."""
        roots = []
        local_app_data = os.environ.get("LOCALAPPDATA")
        program_files = os.environ.get("ProgramFiles")
        program_files_x86 = os.environ.get("ProgramFiles(x86)")
        if local_app_data:
            roots.append(Path(local_app_data) / "Programs" / "KiCad")
        for program_root in (program_files, program_files_x86):
            if program_root:
                roots.append(Path(program_root) / "KiCad")

        found: list[Path] = []
        for root in roots:
            # Standard versioned layout: KiCad/<release>/bin/kicad.exe.
            try:
                found.extend(path for path in root.glob("*/bin/kicad.exe") if path.is_file())
            except OSError:
                continue
            # Also accept a non-versioned manually installed tree.
            direct = root / "bin" / "kicad.exe"
            if direct.is_file():
                found.append(direct)
        return [str(path) for path in sorted(set(found), key=_version_path_key, reverse=True)]

    def _find_executable(self, key: str, executable_names: tuple[str, ...]) -> str | None:
        for name in executable_names:
            path = shutil.which(name)
            if path and valid_executable(path):
                return path
        if os.name == "nt" and key == "kicad":
            return next((path for path in self._windows_kicad_paths() if valid_executable(path)), None)
        return None

    @staticmethod
    def _version_probe(key: str, found: str, version_args: tuple[str, ...]) -> tuple[str, tuple[str, ...], bool]:
        """Return command path/args and whether PE metadata is a safe fallback."""
        executable = Path(found)
        if key == "kicad" and os.name == "nt" and executable.name.casefold() == "kicad.exe":
            cli = executable.with_name("kicad-cli.exe")
            if valid_executable(str(cli)):
                return str(cli), ("version",), True
            # kicad.exe is a GUI application; do not launch it with guessed
            # flags. Read its embedded Windows version resource instead.
            return found, (), True
        return found, version_args, False

    def scan(self, key: str) -> ToolScan:
        tool = TOOLS[key]
        now = datetime.now(timezone.utc).isoformat()
        configured = self.configured_paths.get(key)
        candidate = str(Path(configured).expanduser()) if configured else None
        if candidate and not valid_executable(candidate):
            return ToolScan(key, tool.name, ToolStatus.CONFIG_ERROR, executable=candidate,
                            message="Configured executable path is invalid", checked_at=now)

        found = candidate if candidate else self._find_executable(key, tool.executable_names)
        if not found:
            return ToolScan(key, tool.name, ToolStatus.MISSING,
                            message="Executable was not found on PATH, in standard KiCad install folders, or in configuration",
                            checked_at=now)

        probe_path, probe_args, can_use_file_version = self._version_probe(key, found, tool.version_args)
        if probe_args:
            result = run_command([probe_path, *probe_args], 15)
            output = f"{result.stdout or ''}\n{result.stderr or ''}"
            version = extract_version(output, tool.version_pattern) if result.success else None
            if version:
                return ToolScan(key, tool.name, ToolStatus.VERIFIED, version=version, executable=found,
                                message="Executable and version verified; compatibility requirements are not configured",
                                checked_at=now)
            if not result.success:
                failure = result.message + (": " + result.stderr.strip() if result.stderr.strip() else "")
            else:
                failure = "Executable responded, but no version could be parsed"
        else:
            failure = "Version command is unavailable for this executable"

        if can_use_file_version:
            version = _windows_file_version(found)
            if version:
                return ToolScan(key, tool.name, ToolStatus.VERIFIED, version=version, executable=found,
                                message="Executable exists; version read from its embedded Windows version resource",
                                checked_at=now)
        status = ToolStatus.FAILED if probe_args and not result.success else ToolStatus.UNKNOWN
        return ToolScan(key, tool.name, status, executable=found, message=failure, checked_at=now)

    def scan_all(self) -> list[ToolScan]:
        return [self.scan(key) for key in TOOLS]
