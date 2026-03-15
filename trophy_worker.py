import cv2
import time
import os
import json
from base_worker import BaseWorker

class TrophyWorker(BaseWorker):
    def __init__(self):
        super().__init__("TrophyWorker")
        self.threshold = 0.8
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.template_dir = os.path.join(self.base_dir, 'templates')
        self.state_file = os.path.join(self.base_dir, 'bot_state.json')
        self.scroll_count = 0
        self.max_scrolls = 4  # Scroll this many times looking for prizes before exiting

    def initialize(self):
        if not self.locate_game_window():
            raise Exception("TrophyWorker could not find the game window.")
        self.collect_template = cv2.imread(os.path.join(self.template_dir, 'collect_btn.png'))
        self.ok_template = cv2.imread(os.path.join(self.template_dir, 'ok_btn_trophy.png'))
        self.training_camp_template = cv2.imread(os.path.join(self.template_dir, 'trainig_camp_icon.png'))
        
        if self.collect_template is None:
            print(f"[{self.name}] Warning: 'collect_btn.png' not found.")
        if self.ok_template is None:
            print(f"[{self.name}] Warning: 'ok_btn_trophy.png' not found (cannot exit Trophy Road).")
        if self.training_camp_template is None:
            print(f"[{self.name}] Warning: 'trainig_camp_icon.png' not found.")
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
            data["trophy_status"] = status
            with open(self.state_file, 'w') as f:
                json.dump(data, f)
        except Exception:
            pass

    def is_screen_static(self, img1, img2):
        """Checks if two screen captures are effectively the same (ignoring minor noise)."""
        if img1 is None or img2 is None: return False
        
        # Convert to grayscale and compute difference
        g1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
        g2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
        diff = cv2.absdiff(g1, g2)
        
        # Threshold to ignore minor pixel noise
        _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        changed_pixels = cv2.countNonZero(thresh)
        total_pixels = img1.shape[0] * img1.shape[1]
        
        # If less than 2% of the screen changed, assume static
        return (changed_pixels / total_pixels) < 0.02

    def scroll_down(self):
        """Simulates dragging the screen up to scroll down."""
        if not self.game_window: return
        w = self.window_region['width']
        h = self.window_region['height']
        
        # Drag from 70% down the screen to 45% down the screen (Smaller step)
        self.drag_relative(w // 2, int(h * 0.70), w // 2, int(h * 0.45))
        print(f"[{self.name}] Dragging to scroll down...")

    def execute_step(self):
        # 1. Collect ALL visible prizes before doing anything else
        screen = None
        while True:
            screen = self.capture_screen_cv2()
            collect_coords = self.find_element(screen, self.collect_template, debug_name="collect_btn")
            
            if collect_coords:
                # Lock the Manager state so we don't get killed during animation
                self.report_status("COLLECTING") 
                print(f"[{self.name}] Collecting prize at {collect_coords}")
                self.click_relative(collect_coords[0], collect_coords[1])
                self.scroll_count = 0 # Reset count on successful find
                
                # Handle Chest Opening / Animation (Click center repeatedly)
                w = self.window_region['width']
                h = self.window_region['height']
                print(f"[{self.name}] Clearing animations/chest...")
                for _ in range(8): # Click center for ~8 seconds to clear chest
                    self.click_relative(w // 2, h // 2)
                    time.sleep(1)
                
                # Release the state and continue loop
                self.report_status("IDLE")
                time.sleep(1)
            else:
                break # No more prizes on screen, proceed

        # Check for Training Camp (Bottom Reached) to trigger early exit
        tc_coords = self.find_element(screen, self.training_camp_template, debug_name="training_camp")
        if tc_coords:
            print(f"[{self.name}] Training Camp detected (Bottom Reached).")
            ok_coords = self.find_element(screen, self.ok_template, debug_name="ok_btn")
            if ok_coords:
                print(f"[{self.name}] OK button detected. Clicking...")
                self.click_relative(ok_coords[0], ok_coords[1])
            else:
                print(f"[{self.name}] OK button not found. Clicking Training Camp icon as fallback.")
                self.click_relative(tc_coords[0], tc_coords[1])
            
            self.report_status("EXITING")
            time.sleep(2)
            return

        # 2. Check scroll count. If not exhausted, scroll.
        if self.scroll_count < self.max_scrolls:
            # 'screen' from the loop above is our 'before' state
            screen_before = screen
            
            self.report_status("SCROLLING")
            self.scroll_down()
            time.sleep(1) # Wait for scroll to settle
            
            screen_after = self.capture_screen_cv2()
            
            # Check if screen didn't move (Bottom Reached)
            if self.is_screen_static(screen_before, screen_after):
                print(f"[{self.name}] Screen static after scroll (Bottom Reached). Checking for OK button...")
                # Immediately check for and click the OK button
                ok_coords = self.find_element(screen_after, self.ok_template, debug_name="ok_btn_static")
                if ok_coords:
                    print(f"[{self.name}] OK button found. Clicking to exit.")
                    self.click_relative(ok_coords[0], ok_coords[1])
                    self.report_status("EXITING")
                    time.sleep(2)
                    return
                else:
                    # If we can't find OK, force exit logic for next loop
                    self.scroll_count = self.max_scrolls
            else:
                self.scroll_count += 1
                return # Continued scrolling, end step
        else:
            # 3. If max scrolls reached, try to find OK button to exit
            # Report status to keep the worker alive during this final check
            self.report_status("SCROLLING")
            screen = self.capture_screen_cv2() # Refresh screen
            ok_coords = self.find_element(screen, self.ok_template, debug_name="ok_btn_final")
            if ok_coords:
                print(f"[{self.name}] Max scrolls reached. Exiting Trophy Road.")
                self.click_relative(ok_coords[0], ok_coords[1])
                self.report_status("EXITING")
                time.sleep(2)
            else:
                self.report_status("IDLE")