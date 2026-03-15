import multiprocessing
from bot import BattleWorker
from game_loop_worker import GameLoopWorker
from trophy_worker import TrophyWorker
from manager import ClashManager
from orchestrator import Orchestrator

if __name__ == "__main__":
    multiprocessing.freeze_support()
    
    # Define the list of worker classes to run in parallel.
    # This makes it easy to add or remove workers in the future.
    WORKERS_TO_RUN = [
        BattleWorker,
        GameLoopWorker,
        TrophyWorker,
        ClashManager,
    ]
    
    # Instantiate and start the system
    system = Orchestrator(WORKERS_TO_RUN)
    system.start()