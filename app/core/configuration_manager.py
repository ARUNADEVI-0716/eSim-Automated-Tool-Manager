"""Atomic, user-scoped configuration persistence."""
import json, os, tempfile
from pathlib import Path

class ConfigurationError(Exception):
    """Invalid or unreadable configuration."""

class ConfigurationManager:
    def __init__(self, path: Path | None = None):
        base = Path(os.environ.get("APPDATA") or Path.home() / ".config") / "esim-tool-manager"
        self.path = path or base / "settings.json"
        self.data: dict = {"paths": {}, "application_path_entries": [], "managed_user_path_entries": [], "logging": {"level": "INFO"}, "theme": "dark"}

    def load(self) -> dict:
        try:
            if self.path.exists():
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if (not isinstance(loaded, dict) or not isinstance(loaded.get("paths", {}), dict)
                        or not isinstance(loaded.get("application_path_entries", []), list)
                        or not isinstance(loaded.get("managed_user_path_entries", []), list)):
                    raise ValueError("expected an object with valid paths and PATH entry lists")
                self.data = {**self.data, **loaded}
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            raise ConfigurationError(f"Could not load configuration at {self.path}: {exc}") from exc
        return self.data

    def save(self, data: dict | None = None) -> None:
        if data is not None:
            if (not isinstance(data, dict) or not isinstance(data.get("paths", {}), dict)
                    or not isinstance(data.get("application_path_entries", []), list)
                    or not isinstance(data.get("managed_user_path_entries", []), list)):
                raise ConfigurationError("Configuration must contain valid paths and PATH entry lists")
            self.data = data
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix="settings-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(self.data, stream, indent=2)
                stream.flush(); os.fsync(stream.fileno())
            os.replace(tmp, self.path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

    def reset(self) -> None:
        self.data = {"paths": {}, "application_path_entries": [], "managed_user_path_entries": [], "logging": {"level": "INFO"}, "theme": "dark"}
        self.save()
