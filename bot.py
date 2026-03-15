import cv2
import numpy as np
import pyautogui
import time
import os
import json
from base_worker import BaseWorker

class ClashBot(BaseWorker):
    def __init__(self):
        super().__init__("BotWorker")
        # Confidence threshold for matching images (0 to 1)
        self.threshold = 0.8

        # Get the absolute path of the directory where bot.py is located
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.template_dir = os.path.join(self.base_dir, 'templates')
        self.state_file = os.path.join(self.base_dir, 'bot_state.json')

    def initialize(self):
        # Pre-load the 'Battle' button template once at startup
        self.battle_template = cv2.imread(os.path.join(self.template_dir, 'battle_btn.png'))
        if self.battle_template is None:
            print(f"CRITICAL: Could not find 'battle_btn.png' in {self.template_dir}")

        # Pre-load 'OK' button template
        self.ok_template = cv2.imread(os.path.join(self.template_dir, 'ok_btn.png'))
        # Pre-load Trophy Road OK button template
        self.trophy_ok_template = cv2.imread(os.path.join(self.template_dir, 'trophy_ok_btn.png'))
        
        if self.ok_template is None:
            print(f"Warning: 'ok_btn.png' not found in {self.template_dir}. End-game detection will fail.")
        if self.trophy_ok_template is None:
            print(f"Note: 'trophy_ok_btn.png' not found. Trophy Road bypass will be disabled.")
            
        self.report_to_manager("INITIALIZING")

    def capture_screen(self):
        """Captures the screen and converts to OpenCV format."""
        screenshot = pyautogui.screenshot()
        frame = np.array(screenshot)
        return cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    def find_element(self, screenshot, template):
        """
        Searches for a specific image (template) within the screenshot.
        Returns coordinates if found, else None.
        """
        if template is None:
            return None

        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

        if max_val >= self.threshold:
            # Return the center of the found match
            h, w = template.shape[:2]
            center_x = max_loc[0] + w // 2
            center_y = max_loc[1] + h // 2
            return (center_x, center_y)
        return None

    def deploy_troop(self, x, y):
        """Simulates a click at the specified coordinates."""
        pyautogui.click(x, y)
        print(f"Action: Clicked at {x}, {y}")

    def click_center(self):
        """Clicks the center of the screen to skip animations/chests."""
        width, height = pyautogui.size()
        pyautogui.click(width // 2, height // 2)
        print("Action: Clicked center to clear screen (Chests/Animations).")

    def report_to_manager(self, state, details=None):
        """Writes the current status to a JSON file for the Manager."""
        try:
            # Read existing data to preserve 'command'
            data = self.get_full_state()
            
            # Update only the status fields
            data.update({
                "status": state,
                "last_update": time.time(),
                "details": details or {}
            })

            with open(self.state_file, 'w') as f:
                json.dump(data, f)
        except Exception as e:
            print(f"Error reporting to manager: {e}")

    def get_full_state(self):
        """Reads the entire state file to understand context."""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r') as f:
                    return json.load(f)
        except Exception:
            return {}
        return {}

    def get_manager_command(self):
        """Reads the state file to check for commands from the Manager."""
        return self.get_full_state().get("command")

    def execute_step(self):
        """Single iteration of the game-watching logic."""
        screen = self.capture_screen()
        state_data = self.get_full_state()
        current_command = state_data.get("command")
        current_status = state_data.get("status")

        # 1. Check for Match End (OK Button)
        ok_coords = self.find_element(screen, self.ok_template)
        if ok_coords:
            self.deploy_troop(*ok_coords)
            self.report_to_manager("MATCH_FINISHED")
            time.sleep(2)
            return

        # 1b. Check for Trophy Road / Promotion OK Button
        trophy_coords = self.find_element(screen, self.trophy_ok_template)
        if trophy_coords:
            print("Trophy Road or Promo detected. Clearing...")
            self.deploy_troop(*trophy_coords)
            time.sleep(1)
            return

        # 2. Check for Main Menu / Ready to Start
        battle_coords = self.find_element(screen, self.battle_template)
        if battle_coords:
            if current_command == "START_BATTLE":
                print("Manager signaled START. Entering battle...")
                self.deploy_troop(*battle_coords)
                self.report_to_manager("IN_BATTLE")
            else:
                self.report_to_manager("IDLE_MAIN_MENU")
            return
        
        # 3. Fallback: If we don't see UI and we are post-match, tap center to skip chests.
        if current_status == "MATCH_FINISHED":
            self.click_center()
            time.sleep(1)

if __name__ == "__main__":
    bot = ClashBot()
    bot.run()