"""Operating system adapters."""
import platform
def current_platform() -> str:
    system = platform.system().lower()
    return "windows" if system == "windows" else "linux" if system == "linux" else system
