import os
import cv2
import json
from base_worker import BaseWorker

class ClashManager(BaseWorker):
    def __init__(self):
        # We do not pass a name for a separate process, as this runs in Main
        super().__init__("ManagerBrain")
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.template_dir = os.path.join(self.base_dir, "templates")
        self.state_file = os.path.join(self.base_dir, 'bot_state.json')
        self.threshold = 0.8
        self.active_workers = []

    def initialize(self):
        """Load templates and locate the window."""
        if not self.locate_game_window():
            raise Exception("Manager could not locate the game window.")
        
        self.battle_template = cv2.imread(os.path.join(self.template_dir, 'battle_btn.png'))
        self.ok_battle_template = cv2.imread(os.path.join(self.template_dir, 'ok_btn_battle.png'))
        
        # 1. Trophy Road Marker (Ribbon)
        # NOTE: Crop this template to exclude the changing number! (e.g. just the top header)
        self.trophy_arena_marker_template = cv2.imread(os.path.join(self.template_dir, 'trophy_arena_marker.png'))
        
        # 2. Trophy Road Path (The Bar)
        # We check multiple states to handle scrolling (Completed vs Future)
        self.trophy_path_full_template = cv2.imread(os.path.join(self.template_dir, 'trophy_road_path_full.png'))
        self.trophy_path_empty_template = cv2.imread(os.path.join(self.template_dir, 'trophy_road_path_empty.png'))
        
        # 3. Collect Button (Re-added for redundancy)
        self.collect_template = cv2.imread(os.path.join(self.template_dir, 'collect_btn.png'))
        
        # 4. General Menu Icon (e.g., Gem Counter) to identify any menu screen
        self.menu_icon_template = cv2.imread(os.path.join(self.template_dir, 'menu_icon.png'))

        # 5. Training Camp Icon (Bottom of Trophy Road)
        self.training_camp_template = cv2.imread(os.path.join(self.template_dir, 'trainig_camp_icon.png'))

        # Load Elixir Drop for positive Battle identification
        self.elixir_template = cv2.imread(os.path.join(self.template_dir, 'elixir_drop.png'))
        if self.elixir_template is None:
            print(f"[{self.name}] Warning: 'elixir_drop.png' not found. Battle detection might be less accurate.")

    def _check_template(self, screenshot, template, custom_threshold=None, debug_name=None):
        if template is None: return False
        thresh = custom_threshold if custom_threshold is not None else self.threshold
        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, _ = cv2.minMaxLoc(result)
        if debug_name:
            print(f"[{self.name}] Matching '{debug_name}' confidence: {max_val:.4f} (Threshold: {thresh})")
        return max_val >= thresh

    def _get_worker_status(self):
        """Reads the shared state file to check if a worker is locking the state."""
        try:
            if os.path.exists(self.state_file):
                with open(self.state_file, 'r') as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def analyze_state(self):
        """
        Captures the screen and determines the game state.
        Returns a string representing the state: 'MENU', 'ENDGAME', or 'BATTLE'.
        """
        try:
            # Check if TrophyWorker is busy collecting (Override visual detection)
            state_data = self._get_worker_status()
            trophy_status = state_data.get("trophy_status")
            if trophy_status == "COLLECTING" or trophy_status == "SCROLLING":
                return "TROPHY_ROAD"

            screen = self.capture_screen_cv2()
            
            # Priority 1: Trophy Road (most specific UI elements)
            if (self._check_template(screen, self.trophy_path_full_template) or 
                self._check_template(screen, self.trophy_path_empty_template) or 
                self._check_template(screen, self.trophy_arena_marker_template) or
                self._check_template(screen, self.collect_template) or
                self._check_template(screen, self.training_camp_template)):
                return "TROPHY_ROAD"

            # Priority 2: End Game (Blue Button with "2")
            elif self._check_template(screen, self.ok_battle_template, debug_name="ok_btn_battle_manager"):
                return "ENDGAME"

            # Priority 3: In Battle (Positive ID)
            elif self._check_template(screen, self.elixir_template):
                return "BATTLE"

            # Priority 4: Any Main Menu Screen (battle button or other common UI)
            elif self._check_template(screen, self.battle_template):
                return "MENU"
            elif self._check_template(screen, self.menu_icon_template):
                return "MENU"

            else:
                # If nothing recognized, return UNKNOWN. Do NOT guess INTERMEDIATE.
                # This prevents random clicking when detection flickers (e.g. scrolling).
                return "UNKNOWN"
        except Exception as e:
            print(f"[{self.name}] Analysis Error: {e}")
            return "UNKNOWN"
            
    def execute_step(self):
        # Not used in new architecture
        pass