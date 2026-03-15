import json
import time
import os
from base_worker import BaseWorker

class ClashManager(BaseWorker):
    def __init__(self):
        super().__init__("ManagerBrain")
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.state_file = os.path.join(self.base_dir, "bot_state.json")

    def initialize(self):
        """Ensure the state file exists and has an initial safe state."""
        if not os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'w') as f:
                    json.dump({"status": "STARTING", "command": "WAIT"}, f)
            except Exception as e:
                print(f"[{self.name}] Initialization Error: {e}")

    def update_command(self, command):
        """Updates the shared state with a new command for the bot."""
        try:
            data = {}
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
            
            data["command"] = command
            with open(self.state_file, 'w') as f:
                json.dump(data, f)
        except Exception as e:
            print(f"[{self.name}] Error updating command: {e}")

    def execute_step(self):
        """Monitor the bot's reported status and issue high-level instructions."""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    bot_data = json.load(f)
                
                status = bot_data.get("status")

                if status == "IDLE_MAIN_MENU":
                    print(f"[{self.name}] Main Menu detected. Assessing deck/upgrades...")
                    time.sleep(2)  # Simulate time taken to check upgrades
                    print(f"[{self.name}] Signaling START_BATTLE.")
                    self.update_command("START_BATTLE")

                elif status == "MATCH_FINISHED":
                    print(f"[{self.name}] Match finished. Resetting command state.")
                    self.update_command("WAIT")

            except (json.JSONDecodeError, IOError):
                # Handle potential file access conflicts silently
                pass
        time.sleep(1) # Pacing for the manager loop

if __name__ == "__main__":
    mgr = ClashManager()
    mgr.run()