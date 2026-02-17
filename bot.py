import cv2
import numpy as np
import pyautogui
import time
import os
import sys
import ctypes
import logging
from datetime import datetime

# Create logs folder if it doesn't exist
LOGS_FOLDER = "logs"
os.makedirs(LOGS_FOLDER, exist_ok=True)

# Setup logging to file
LOG_FILE = os.path.join(LOGS_FOLDER, f"bot_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s | %(levelname)-7s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)  # Also print to console
    ]
)
logger = logging.getLogger(__name__)

def is_admin():
    """Check if script is running as Administrator."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

# Check for admin rights
if not is_admin():
    print("="*60)
    print("WARNING: Script is NOT running as Administrator!")
    print("MuMu emulator runs as Admin, so this script must too.")
    print("")
    print("To fix: Right-click on Command Prompt/PowerShell/VS Code")
    print("        and select 'Run as administrator', then run again.")
    print("="*60)
    input("\nPress Enter to try anyway, or close and restart as Admin...")

# Configuration
SCREENS_FOLDER = "screens"
CONFIDENCE_THRESHOLD = 0.7  # Adjust if templates aren't being found (lower = more lenient)
CHECK_INTERVAL = 0.5  # Seconds between screen checks
CLICK_DELAY = 0.5  # Delay after clicking before next action
MAX_WAIT_TIME = 35  # Maximum seconds to wait for an image before timeout (0 = infinite)

# MuMu emulator region (x, y, width, height) - set to None to search entire screen
# Based on your setup, the emulator is on the right side of the screen
# Adjust these values if needed to match your emulator window position
EMULATOR_REGION = (1100, 0, 900, 1080)  # Search only the right side of screen where MuMu is

# PyAutoGUI settings
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.25  # Pause between pyautogui commands


def click_at(x, y):
    """Click at coordinates using pyautogui with debug output."""
    x, y = int(x), int(y)
    
    logger.debug(f"Moving mouse to ({x}, {y})...")
    pyautogui.moveTo(x, y, duration=0.3)
    
    current_pos = pyautogui.position()
    logger.debug(f"Mouse now at: {current_pos}")
    
    time.sleep(0.2)
    
    logger.debug(f"Clicking...")
    pyautogui.click(clicks=1, interval=0.1, button='left')
    
    logger.info(f"CLICK at ({x}, {y})")


def take_screenshot(region=None):
    """Capture screenshot of the screen or specific region."""
    if region is None:
        region = EMULATOR_REGION  # Use emulator region by default
    screenshot = pyautogui.screenshot(region=region)
    screenshot_np = np.array(screenshot)
    screenshot_cv = cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2BGR)
    return screenshot_cv, region  # Return region so we can adjust click coordinates


def load_template(template_name):
    """Load a template image from the screens folder."""
    template_path = os.path.join(SCREENS_FOLDER, template_name)
    if not os.path.exists(template_path):
        print(f"[ERROR] Template not found: {template_path}")
        return None
    
    template = cv2.imread(template_path)
    if template is None:
        print(f"[ERROR] Failed to load template: {template_path}")
        return None
    
    return template


def find_template_on_screen(template, screenshot, confidence=CONFIDENCE_THRESHOLD):
    """
    Find template image on screenshot using OpenCV template matching.
    Returns (x, y) center coordinates if found, None otherwise.
    """
    # Convert both to grayscale for better matching
    screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
    
    # Get template dimensions
    h, w = template_gray.shape
    
    # Perform template matching
    result = cv2.matchTemplate(screenshot_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    
    # Find the best match
    min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
    
    if max_val >= confidence:
        # Calculate center of the matched region
        center_x = max_loc[0] + w // 2
        center_y = max_loc[1] + h // 2
        return (center_x, center_y, max_val)
    
    return None


def wait_and_click(template_name, timeout=MAX_WAIT_TIME, region=None):
    """
    Wait for a template to appear on screen and click it.
    Returns True if clicked successfully, False if timeout.
    """
    template = load_template(template_name)
    if template is None:
        return False
    
    logger.info(f"SEARCHING for {template_name}...")
    start_time = time.time()
    last_log_time = 0
    
    while True:
        # Check timeout
        if timeout > 0 and (time.time() - start_time) > timeout:
            logger.warning(f"TIMEOUT: Could not find {template_name} within {timeout} seconds")
            return False
        
        # Take screenshot (returns screenshot and the region used)
        screenshot, used_region = take_screenshot(region)
        
        # Try to find template
        result = find_template_on_screen(template, screenshot)
        
        # Log confidence every 3 seconds
        elapsed = time.time() - start_time
        if elapsed - last_log_time >= 3:
            screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
            template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
            match_result = cv2.matchTemplate(screenshot_gray, template_gray, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, _ = cv2.minMaxLoc(match_result)
            logger.info(f"  conf={max_val:.3f} (need {CONFIDENCE_THRESHOLD}) elapsed={elapsed:.0f}s")
            last_log_time = elapsed
        
        if result:
            x, y, confidence = result
            
            # Adjust coordinates if we used a region (add region offset)
            if used_region:
                x += used_region[0]  # Add region X offset
                y += used_region[1]  # Add region Y offset
            
            # Validate part_4 position - it matches falsely at bottom of screen (~Y 879)
            # The correct match is around Y 750-760, reject matches below Y 820
            if template_name == "part_4.png" and y > 820:
                logger.debug(f"REJECTED part_4.png at Y={y} (too low, likely false positive)")
                time.sleep(CHECK_INTERVAL)
                continue  # Keep searching for correct match
            
            # Apply click offset adjustments for specific templates
            if template_name == "part_6.png":
                y += 15  # Click 15 pixels lower for this button
                logger.debug(f"Adjusted Y+15px for {template_name}")
            elif template_name == "part_7.png":
                y -= 15  # Click 15 pixels higher for this button
                logger.debug(f"Adjusted Y-15px for {template_name}")
            
            logger.info(f"FOUND {template_name} at ({x}, {y}) confidence={confidence:.3f}")
            
            # Wait before clicking
            logger.debug("Waiting 2 seconds before clicking...")
            time.sleep(2.0)
            
            # Use win32api for clicking (works with emulators)
            click_at(x, y)
            logger.info(f"CLICKED {template_name} at ({x}, {y})")
            
            time.sleep(CLICK_DELAY)
            return True
        
        # Wait before next check
        time.sleep(CHECK_INTERVAL)


def run_setup_sequence():
    """Run the initial setup sequence (parts 1-5)."""
    logger.info("="*50)
    logger.info("STARTING SETUP SEQUENCE")
    logger.info("="*50)
    
    for i in range(1, 6):
        template_name = f"part_{i}.png"
        logger.info(f"--- Step {i}/5: {template_name} ---")
        
        if not wait_and_click(template_name):
            logger.error(f"Setup FAILED at step {i}")
            return False
        
        logger.info(f"Step {i} COMPLETED")
        
        # Wait after part_2 before continuing
        if i == 2:
            logger.info("Waiting 3 seconds...")
            time.sleep(3)
    
    logger.info("SETUP SEQUENCE COMPLETED!")
    return True


def run_main_loop():
    """Run the main loop: part_6 -> part_7 -> part_8 -> repeat."""
    logger.info("="*50)
    logger.info("STARTING MAIN LOOP (Ctrl+C to stop)")
    logger.info("="*50)
    
    loop_count = 0
    
    while True:
        loop_count += 1
        logger.info(f"{'='*30}")
        logger.info(f"LOOP ITERATION #{loop_count}")
        logger.info(f"{'='*30}")
        
        # Part 6
        logger.info("--- Waiting for part_6.png ---")
        if not wait_and_click("part_6.png"):
            logger.error("FAILED part_6.png, restarting from part_1...")
            if not run_setup_sequence():
                logger.error("Setup sequence failed, continuing to retry...")
            continue
        
        # Part 7
        logger.info("--- Waiting for part_7.png ---")
        if not wait_and_click("part_7.png"):
            logger.warning("FAILED part_7.png, going back to part_6...")
            continue
        
        # Part 8
        logger.info("--- Waiting for part_8.png ---")
        if not wait_and_click("part_8.png"):
            logger.warning("FAILED part_8.png, going back to part_6...")
            continue
        
        logger.info(f"SUCCESS: Completed loop iteration #{loop_count}")


def main():
    """Main entry point."""
    logger.info("="*60)
    logger.info("       AUTOMATED GAME BOT - OpenCV + PyAutoGUI")
    logger.info("="*60)
    logger.info(f"Log file: {LOG_FILE}")
    logger.info(f"PyAutoGUI Failsafe: Move mouse to screen corner to abort!")
    logger.info(f"Confidence Threshold: {CONFIDENCE_THRESHOLD}")
    logger.info(f"Check Interval: {CHECK_INTERVAL}s")
    logger.info(f"Max Wait Time: {MAX_WAIT_TIME}s (0 = infinite)")
    logger.info(f"Emulator Region: {EMULATOR_REGION}")
    logger.info("-"*60)
    
    # Verify all template files exist
    logger.info("Checking template files...")
    all_templates_exist = True
    for i in range(1, 9):
        template_path = os.path.join(SCREENS_FOLDER, f"part_{i}.png")
        if os.path.exists(template_path):
            logger.info(f"  ✓ part_{i}.png found")
        else:
            logger.error(f"  ✗ part_{i}.png MISSING")
            all_templates_exist = False
    
    if not all_templates_exist:
        logger.error("Some template files are missing. Please check the screens folder.")
        sys.exit(1)
    
    logger.info("All template files found!")
    
    # Give user time to switch to the game window
    logger.info("Starting in 5 seconds... Switch to your MuMu emulator window!")
    for i in range(5, 0, -1):
        print(f"  {i}...")
        time.sleep(1)
    
    try:
        # Run setup sequence (parts 1-5)
        if not run_setup_sequence():
            logger.error("Setup failed. Exiting.")
            sys.exit(1)
        
        # Run main loop (parts 6 -> 7 -> 8 -> repeat)
        run_main_loop()
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user (Ctrl+C)")
        sys.exit(0)


if __name__ == "__main__":
    main()
