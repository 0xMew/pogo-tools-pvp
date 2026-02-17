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
LOG_FILE = os.path.join(LOGS_FOLDER, f"bot2_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s | %(levelname)-7s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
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

# ============================================================================
# CONFIGURATION
# ============================================================================

SCREENS_FOLDER = "screens"
CONFIDENCE_THRESHOLD = 0.5  # Lowered - just needs to verify element is present
CHECK_INTERVAL = 0.5
CLICK_DELAY = 0.5
MAX_WAIT_TIME = 60  # Maximum seconds to wait for an image

# MuMu emulator region
EMULATOR_REGION = (1100, 0, 900, 1080)

# ============================================================================
# FIXED COORDINATES FROM LOG ANALYSIS (Best confidence scores...for now)
# ============================================================================

COORDS = {
    "part_1": (1278, 878),   # conf 0.727
    "part_2": (1270, 378),   # conf 0.999
    "part_3": (1593, 798),   # conf 1.000
    "part_4": (1427, 651),   # conf 1.000 (moved 50px higher bcs of ultra league)
    "part_5": (1434, 597),   # conf 1.000
    "part_6": (1438, 849),   # conf 1.000
    "part_7": (1357, 809),   # conf 1.000
    "part_8": (1431, 623),   # conf 0.986
}

# PyAutoGUI settings
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.25


# ============================================================================
# TEMPLATE MATCHING FUNCTIONS
# ============================================================================

def take_screenshot(region=None):
    """Capture screenshot of the screen or specific region."""
    if region is None:
        region = EMULATOR_REGION
    screenshot = pyautogui.screenshot(region=region)
    screenshot_np = np.array(screenshot)
    screenshot_cv = cv2.cvtColor(screenshot_np, cv2.COLOR_RGB2BGR)
    return screenshot_cv, region


def load_template(template_name):
    """Load a template image from the screens folder."""
    template_path = os.path.join(SCREENS_FOLDER, template_name)
    if not os.path.exists(template_path):
        logger.error(f"Template not found: {template_path}")
        return None
    template = cv2.imread(template_path)
    if template is None:
        logger.error(f"Failed to load template: {template_path}")
        return None
    return template


def is_template_visible(template_name, confidence=CONFIDENCE_THRESHOLD):
    """Check if template is visible on screen. Returns confidence if found, 0 otherwise."""
    template = load_template(template_name)
    if template is None:
        return 0
    
    screenshot, _ = take_screenshot()
    
    # Convert to grayscale
    screenshot_gray = cv2.cvtColor(screenshot, cv2.COLOR_BGR2GRAY)
    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)
    
    # Template matching
    result = cv2.matchTemplate(screenshot_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    _, max_val, _, _ = cv2.minMaxLoc(result)
    
    return max_val


def wait_for_template(template_name, timeout=MAX_WAIT_TIME, confidence=CONFIDENCE_THRESHOLD):
    """Wait until template is visible on screen. Returns True if found, False if timeout."""
    logger.info(f"WAITING for {template_name}...")
    start_time = time.time()
    last_log_time = 0
    
    while True:
        elapsed = time.time() - start_time
        
        # Check timeout
        if timeout > 0 and elapsed > timeout:
            logger.warning(f"TIMEOUT: {template_name} not found within {timeout}s")
            return False
        
        # Check if visible
        conf = is_template_visible(template_name, confidence)
        
        if conf >= confidence:
            logger.info(f"FOUND {template_name} (conf={conf:.3f})")
            return True
        
        # Log progress every 3 seconds
        if elapsed - last_log_time >= 3:
            logger.info(f"  conf={conf:.3f} (need {confidence}) elapsed={elapsed:.0f}s")
            last_log_time = elapsed
        
        time.sleep(CHECK_INTERVAL)


def click_at(x, y, name=""):
    """Click at coordinates using pyautogui with debug output."""
    x, y = int(x), int(y)
    
    logger.debug(f"Moving mouse to ({x}, {y})...")
    pyautogui.moveTo(x, y, duration=0.3)
    
    time.sleep(0.2)
    
    logger.debug(f"Clicking...")
    pyautogui.click(clicks=1, interval=0.1, button='left')
    
    logger.info(f"CLICKED {name} at ({x}, {y})")
    time.sleep(CLICK_DELAY)


def wait_and_click(part_name):
    """Wait for template to appear, then click at fixed coordinates."""
    template_name = f"{part_name}.png"
    
    # Use higher confidence for part_8 to avoid false positives
    conf = 0.75 if part_name == "part_8" else CONFIDENCE_THRESHOLD
    
    if not wait_for_template(template_name, confidence=conf):
        return False
    
    # Extra wait before clicking part_2
    if part_name == "part_2":
        time.sleep(1.0)
    
    # Click at fixed coordinates (not calculated from template)
    x, y = COORDS[part_name]
    click_at(x, y, part_name)
    return True


def run_setup_sequence():
    """Run the initial setup sequence (parts 1-5)."""
    logger.info("="*50)
    logger.info("STARTING SETUP SEQUENCE")
    logger.info("="*50)
    
    for i in range(1, 6):
        part_name = f"part_{i}"
        logger.info(f"--- Step {i}/5: {part_name} ---")
        
        if not wait_and_click(part_name):
            logger.error(f"Setup FAILED at step {i}")
            return False
        
        logger.info(f"Step {i} COMPLETED")
        
        # Extra wait after part_2
        if i == 2:
            logger.info("Waiting 3 seconds...")
            time.sleep(3)
    
    logger.info("SETUP SEQUENCE COMPLETED!")
    return True


def run_main_loop():
    """Run the main loop (parts 6-7-8, repeat)."""
    logger.info("="*50)
    logger.info("STARTING MAIN LOOP (Ctrl+C to stop)")
    logger.info("="*50)
    
    iteration = 0
    
    while True:
        iteration += 1
        logger.info("="*30)
        logger.info(f"LOOP ITERATION #{iteration}")
        logger.info("="*30)
        
        # Restart at iteration 9, then every 8 iterations (9, 17, 25, 33, ...)
        needs_restart = (iteration == 9) or (iteration > 9 and (iteration - 9) % 8 == 0)
        
        if needs_restart:
            logger.info("="*50)
            logger.info(f"ITERATION {iteration} - RESTARTING FROM PART_1")
            logger.info("="*50)
            
            # Run full setup sequence (parts 1-5)
            if not run_setup_sequence():
                logger.error("Setup sequence failed during restart!")
                continue
            
            # After setup, continue with the loop (part 6-7-8)
            logger.info("Setup complete, continuing main loop...")
        
        # Part 6
        logger.info("--- Waiting for part_6 ---")
        if not wait_and_click("part_6"):
            logger.error("Failed to find part_6")
            continue
        
        # Part 7
        logger.info("--- Waiting for part_7 ---")
        if not wait_and_click("part_7"):
            logger.error("Failed to find part_7")
            continue
        
        # Part 8
        logger.info("--- Waiting for part_8 ---")
        if not wait_and_click("part_8"):
            logger.error("Failed to find part_8")
            continue
        
        logger.info(f"SUCCESS: Completed loop iteration #{iteration}")


def main():
    """Main entry point."""
    logger.info("="*60)
    logger.info("   GAME BOT - Fixed Coords + Template Verification")
    logger.info("="*60)
    logger.info(f"Log file: {LOG_FILE}")
    logger.info("PyAutoGUI Failsafe: Move mouse to screen corner to abort!")
    logger.info(f"Confidence Threshold: {CONFIDENCE_THRESHOLD}")
    logger.info(f"Max Wait Time: {MAX_WAIT_TIME}s")
    logger.info("-"*60)
    logger.info("Fixed coordinates loaded:")
    for name, coords in COORDS.items():
        logger.info(f"  {name}: {coords}")
    logger.info("-"*60)
    
    # Verify template files exist
    logger.info("Checking template files...")
    all_found = True
    for i in range(1, 9):
        template_name = f"part_{i}.png"
        template_path = os.path.join(SCREENS_FOLDER, template_name)
        if os.path.exists(template_path):
            logger.info(f"  ✓ {template_name} found")
        else:
            logger.error(f"  ✗ {template_name} NOT FOUND!")
            all_found = False
    
    if not all_found:
        logger.error("Missing template files! Aborting.")
        return
    
    # Countdown before starting
    logger.info("Starting in 5 seconds... Switch to your MuMu emulator window!")
    for i in range(5, 0, -1):
        print(f"  {i}...")
        time.sleep(1)
    
    try:
        # Run setup sequence
        if not run_setup_sequence():
            logger.error("Setup sequence failed!")
            return
        
        # Run main loop
        run_main_loop()
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user (Ctrl+C)")
    except pyautogui.FailSafeException:
        logger.warning("FAILSAFE triggered! Mouse moved to corner.")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise


if __name__ == "__main__":
    main()
