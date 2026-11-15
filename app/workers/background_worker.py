"""QRunnable wrapper that returns work results to the GUI thread."""
from PySide6.QtCore import QObject, QRunnable, Signal

class WorkerSignals(QObject):
    started = Signal(str)
    finished = Signal(object)
    failed = Signal(str)

class BackgroundWorker(QRunnable):
    def __init__(self, function, label="Working…"):
        super().__init__(); self.function = function; self.label = label; self.signals = WorkerSignals()
    def run(self):
        self.signals.started.emit(self.label)
        try: self.signals.finished.emit(self.function())
        except Exception as exc: self.signals.failed.emit(str(exc))
