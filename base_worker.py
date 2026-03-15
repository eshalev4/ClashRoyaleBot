from abc import ABC, abstractmethod
import time

class BaseWorker(ABC):
    """Abstract Interface for all Bot Components."""
    def __init__(self, name):
        self.name = name
        self.running = True

    @abstractmethod
    def initialize(self):
        """Logic to run before the main loop starts (e.g., loading templates)."""
        pass

    @abstractmethod
    def execute_step(self):
        """The core logic executed in every iteration of the loop."""
        pass

    def cleanup(self):
        """Logic to run when the process is terminated."""
        pass

    def run(self):
        """The standard lifecycle runner for the process."""
        try:
            print(f"[{self.name}] Initializing...")
            self.initialize()
            print(f"[{self.name}] Running.")
            while self.running:
                self.execute_step()
                time.sleep(0.1)  # Minimal sleep to prevent CPU spiking
        except Exception as e:
            print(f"[{self.name}] CRITICAL ERROR: {e}")
        finally:
            self.cleanup()
            print(f"[{self.name}] Process Cleaned Up.")