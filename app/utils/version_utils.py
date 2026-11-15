"""Version extraction and comparison without external dependencies."""
import re

def extract_version(text: str, pattern: str = r"(?i)(\d+(?:\.\d+)*(?:[-+.]?[A-Za-z][A-Za-z0-9.-]*)?)") -> str | None:
    match = re.search(pattern, text or "")
    return match.group(1) if match else None

def _parts(version: str) -> tuple:
    match = re.match(r"^\s*(\d+(?:\.\d+)*)(.*)$", version)
    if not match:
        raise ValueError(f"Invalid version: {version!r}")
    nums = tuple(int(x) for x in match.group(1).split("."))
    suffix = match.group(2).lower()
    # Stable releases sort after prereleases of the same numeric version.
    return nums, (1, "") if not suffix else (0, suffix)

def compare_versions(left: str, right: str) -> int:
    a, b = _parts(left), _parts(right)
    width = max(len(a[0]), len(b[0]))
    av, bv = a[0] + (0,) * (width-len(a[0])), b[0] + (0,) * (width-len(b[0]))
    return (av > bv) - (av < bv) or (a[1] > b[1]) - (a[1] < b[1])
