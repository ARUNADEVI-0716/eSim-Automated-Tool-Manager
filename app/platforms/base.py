"""Common package-manager adapter interface."""
from abc import ABC, abstractmethod
from app.models.operation_result import OperationResult

class PlatformAdapter(ABC):
    name = "Unsupported"
    @abstractmethod
    def manager_available(self) -> bool: ...
    @abstractmethod
    def install(self, package: str, update: bool = False, timeout: int = 1800) -> OperationResult: ...
    @abstractmethod
    def check_update(self, package: str) -> tuple[str | None, str]: ...
