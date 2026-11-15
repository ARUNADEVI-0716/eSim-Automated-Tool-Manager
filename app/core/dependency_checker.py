"""Dependency diagnostics and honest report export."""
import json
from dataclasses import asdict
from pathlib import Path
from app.core.tool_detector import ToolDetector
from app.models.tool import ToolStatus

class DependencyChecker:
    def __init__(self, detector: ToolDetector): self.detector = detector
    def scan(self): return self.detector.scan_all()
    @staticmethod
    def export(results, path: Path, fmt: str = "json", recommendations: dict[str, str] | None = None) -> None:
        recommendations = recommendations or {}
        records = [{**asdict(r), "status": r.status.value,
                    "recommendation": recommendations.get(r.key, "Rescan to refresh this diagnostic.")} for r in results]
        if fmt == "json": content = json.dumps(records, indent=2)
        elif fmt == "markdown":
            content = ("# eSim dependency report\n\n| Tool | Status | Version | Executable | Checked at (UTC) | Details | Recommended action |\n"
                       "|---|---|---|---|---|---|---|\n" + "\n".join(
                           f"| {r['name']} | {r['status']} | {r['version'] or '—'} | {r['executable'] or '—'} | {r['checked_at'] or '—'} | {r['message']} | {r['recommendation']} |"
                           for r in records))
        else: raise ValueError("format must be json or markdown")
        path.write_text(content, encoding="utf-8")
