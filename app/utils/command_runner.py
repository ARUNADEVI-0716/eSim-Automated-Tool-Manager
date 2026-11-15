"""Safe subprocess wrapper; callers supply argument arrays, never shell text."""
import subprocess
from app.models.operation_result import OperationResult

def run_command(args: list[str], timeout: int = 30) -> OperationResult:
    if not args or any(not isinstance(arg, str) or "\0" in arg for arg in args):
        return OperationResult(False, "Invalid command arguments")
    try:
        # Keep localized output readable where possible, while never letting
        # an unexpected console code page turn a completed command into a
        # UnicodeDecodeError in the caller.
        proc = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout, shell=False, check=False)
    except FileNotFoundError:
        return OperationResult(False, f"Command not found: {args[0]}")
    except subprocess.TimeoutExpired:
        return OperationResult(False, f"Command timed out after {timeout} seconds")
    except OSError as exc:
        return OperationResult(False, f"Could not run command: {exc}")
    return OperationResult(proc.returncode == 0, "Command completed" if proc.returncode == 0 else f"Command failed with exit code {proc.returncode}", proc.returncode, proc.stdout, proc.stderr)
