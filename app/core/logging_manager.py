"""Application logging and structured activity history."""
import logging, os
from pathlib import Path
from datetime import datetime, timezone

class ActivityLog:
    def __init__(self, path: Path | None = None):
        self.path = path or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "eSimToolManager" / "manager.log"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(f"esim_tool_manager.{self.path.resolve()}")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.FileHandler(self.path, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s\t%(levelname)s\t%(message)s"))
            self.logger.addHandler(handler)
    def record(self, operation: str, tool: str, status: str, message: str) -> None:
        self.logger.info("%s\t%s\t%s\t%s", operation, tool, status, message)
    def read(self) -> list[str]:
        try: return self.path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError: return []
    def read_entries(self) -> list[dict[str, str]]:
        entries = []
        for line in self.read():
            parts = line.split("\t", 5)
            if len(parts) == 6:
                timestamp, severity, operation, tool, status, message = parts
            else:
                timestamp, severity, operation, tool, status, message = "", "INFO", "event", "", "unknown", line
            entries.append({"timestamp": timestamp, "severity": severity, "operation": operation,
                            "tool": tool, "status": status, "message": message})
        return entries
    def clear(self) -> None:
        for handler in self.logger.handlers:
            handler.flush()
        self.path.write_text("", encoding="utf-8")
