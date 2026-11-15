"""Allowlisted external tools and package identities."""
from app.models.tool import ToolDefinition

TOOLS = {
    "kicad": ToolDefinition("kicad", "KiCad", ("kicad-cli", "kicad-cli.exe", "kicad.exe"), ("version",),
        {"windows": "KiCad.KiCad", "linux": "kicad"}, "https://www.kicad.org/download/"),
    "ngspice": ToolDefinition("ngspice", "Ngspice", ("ngspice", "ngspice.exe"), ("--version",),
        {"linux": "ngspice"}, "https://ngspice.sourceforge.io/download.html"),
}

def all_tools() -> tuple[ToolDefinition, ...]:
    return tuple(TOOLS.values())
