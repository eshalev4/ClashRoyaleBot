import cv2
import time
import os
import json
from base_worker import BaseWorker

class GameLoopWorker(BaseWorker):
    def __init__(self):
        super().__init__("GameLoopWorker")
        self.threshold = 0.8
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.template_dir = os.path.join(self.base_dir, 'templates')
        self.state_file = os.path.join(self.base_dir, 'bot_state.json')

    def initialize(self):
        if not self.locate_game_window():
            raise Exception("GameLoopWorker could not find the game window.")

        self.battle_template = cv2.imread(os.path.join(self.template_dir, 'battle_btn.png'))
        self.ok_template = cv2.imread(os.path.join(self.template_dir, 'ok_btn_battle.png'))
        
        if self.battle_template is None:
            print(f"[{self.name}] Warning: 'battle_btn.png' not found.")
        if self.ok_template is None:
            print(f"[{self.name}] Warning: 'ok_btn_battle.png' not found.")
        return True
        
    def find_element(self, screenshot, template, custom_threshold=None, debug_name=None):
        if template is None: return None
        thresh = custom_threshold if custom_threshold is not None else self.threshold
        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        if debug_name:
            print(f"[{self.name}] Matching '{debug_name}' confidence: {max_val:.4f} (Threshold: {thresh})")
        if max_val >= thresh:
            h, w = template.shape[:2]
            return (max_loc[0] + w // 2, max_loc[1] + h // 2)
        return None

    def report_status(self, status):
        try:
            data = {}
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r') as f:
                    data = json.load(f)
            
            # Write to a specific key so we don't overwrite the BattleWorker
            data["game_loop_status"] = status
            
            with open(self.state_file, 'w') as f:
                json.dump(data, f)
        except Exception:
            pass

    def click(self, coords):
        self.click_relative(coords[0], coords[1])

    def click_center(self):
        w = self.window_region['width']
        h = self.window_region['height']
        self.click_relative(w // 2, h // 2)

    def execute_step(self):
        screen = self.capture_screen_cv2()

        # 1. Check for End of Match (OK Button)
        ok_coords = self.find_element(screen, self.ok_template, debug_name="ok_btn")
        if ok_coords:
            print(f"[{self.name}] OK button detected. Clicking...")
            self.click(ok_coords)
            self.report_status("MATCH_FINISHED")
            time.sleep(2)
            return

        # 2. Check for Main Menu (Battle Button)
        battle_coords = self.find_element(screen, self.battle_template)
        if battle_coords:
            # If we are running and see the button, simply click it.
            print(f"[{self.name}] Starting Battle...")
            self.click(battle_coords)
            self.report_status("STARTING_GAME")
            time.sleep(3) # Wait for animation
            return
        else:
            # We are in MENU state (per Manager) but cannot find the Battle Button.
            # We are likely on the Shop, Social, or Deck tab.
            # We need to click the 'Battle Tab' icon (usually the middle icon at the bottom).
            print(f"[{self.name}] In Menu but Battle Button not found. Attempting to switch tab...")
            
            if self.window_region:
                # Click bottom center of the game window
                w = self.window_region['width']
                h = self.window_region['height']
                # The Battle tab is the 3rd of 5 icons, roughly in the middle, near the bottom.
                self.click_relative(w // 2, h - 30) 
                time.sleep(1)

        # 3. If we are supposedly in 'MATCH_FINISHED' or 'MAIN_MENU' but see nothing, 
        # we might need to click chests/clear screen.
        # We check the reported status from the file to know our last state.
        # For simplicity, we just idle here.