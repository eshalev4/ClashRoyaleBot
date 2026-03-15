import multiprocessing
import time
import sys
from bot import ClashBot
from manager import ClashManager

def _worker_entry_point(worker_class):
    """Top-level function to instantiate and run a worker.
    Being at the top level makes this safely picklable on Windows.
    """
    worker = worker_class()
    worker.run()

class Orchestrator:
    def __init__(self, workers):
        """Takes a list of Worker classes to run in parallel."""
        self.workers = workers
        self.processes = []

    def start(self):
        """Launches all workers."""
        print("=== Clash Royale Bot System Orchestrator ===")
        for worker_class in self.workers:
            p = multiprocessing.Process(target=_worker_entry_point, args=(worker_class,))
            p.start()
            self.processes.append(p)
        
        print(f"System Online. Monitoring {len(self.processes)} processes.")
        self._monitor()

    def _monitor(self):
        """Keeps the main thread alive and handles shutdown."""
        try:
            while all(p.is_alive() for p in self.processes):
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[Orchestrator] Shutdown signal received. Terminating processes...")
            for p in self.processes:
                p.terminate()
            print("[Orchestrator] System offline.")
            sys.exit(0)

if __name__ == "__main__":
    multiprocessing.freeze_support()
    
    # Factory Setup: Define what workers to run
    system = Orchestrator([ClashBot, ClashManager])
    system.start()