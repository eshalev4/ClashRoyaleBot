import cv2
import pyautogui
import numpy as np

try:
    print("Capturing screen...")
    screenshot = pyautogui.screenshot()
    frame = np.array(screenshot)
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    cv2.imshow('Bot View', frame)
    print("Displaying window. Press any key or wait 5 seconds to close.")
    cv2.waitKey(5000)
    cv2.destroyAllWindows()
    print("Setup successful!")
except Exception as e:
    print(f"Error during setup: {e}")
    print("Please ensure BlueStacks is running and properly configured.")