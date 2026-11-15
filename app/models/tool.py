"""Tool and scan result models."""
from dataclasses import dataclass, field
from enum import Enum


class ToolStatus(str, Enum):
    VERIFIED = "Installed and verified"
    MISSING = "Missing"
    INCOMPATIBLE = "Version incompatible"
    CONFIG_ERROR = "Configuration error"
    FAILED = "Verification failed"
    UNKNOWN = "Unknown or not checked"


@dataclass(frozen=True)
class ToolDefinition:
    key: str
    name: str
    executable_names: tuple[str, ...]
    version_args: tuple[str, ...]
    package_ids: dict[str, str]
    official_url: str
    version_pattern: str = r"(?i)(\d+(?:\.\d+)*(?:[-+.]?[A-Za-z][A-Za-z0-9.-]*)?)"


@dataclass
class ToolScan:
    key: str
    name: str
    status: ToolStatus = ToolStatus.UNKNOWN
    version: str | None = None
    executable: str | None = None
    message: str = "Not scanned"
    checked_at: str | None = None
    details: list[str] = field(default_factory=list)
