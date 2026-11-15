"""Outcome model for commands and user operations."""
from dataclasses import dataclass


@dataclass
class OperationResult:
    success: bool
    message: str
    returncode: int | None = None
    stdout: str = ""
    stderr: str = ""
