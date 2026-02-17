# Pogo Tools PVP - Pokemon Go Bot For PVP Medals

An automated bot using Python, OpenCV template matching, and PyAutoGUI for clicking UI elements.
This particular bot is set to complete platinum medals in Pokemon Go PVP challanges.
Current setup is for master league, with some changes it works also for great league and ultra league.
The bot acts as a opponent - the user has to fight manually (it takes 3 clicks)

## Prerequisites

- Python 3.8 or higher
- MuMu Emulator v2.7.23 (Android 6)
- If using the pre-calibrated script, MuMu resolution has to be custom -  1280x640, DPI 213

## Installation

1. **Clone/Download the project** to your local machine

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Verify template images** are in the `screens/` folder:
   - `part_1.png` through `part_8.png`
   - These are not included in the project for obvious reasons


## Usage

1. **Start your MuMu emulator** and open the game
   - Make sure to have no pending friends requests
   - After logging in, click on your account and go to the 'friends' section, then go back to the game (this needs to be done for proper UI setup)

2. **Run the bot:**
   ```bash
   python bot.py OR bot2.py
   ```

3. **Switch to the emulator window** within 5 seconds (countdown shown in terminal)

4. **The bot will:**
   - Run setup sequence: Click `part_1` → `part_2` → `part_3` → `part_4` → `part_5`
   - Enter main loop: `part_6` → `part_7` → `part_8` → back to `part_6` (repeats)

5. **To stop the bot:**
   - Press `Ctrl+C` in the terminal

## Configuration

Edit these values at the top of `bot.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `CONFIDENCE_THRESHOLD` | `0.8` | Match confidence (0.0-1.0). Lower = more lenient matching |
| `CHECK_INTERVAL` | `0.5` | Seconds between screen scans |
| `CLICK_DELAY` | `0.3` | Delay after each click |
| `MAX_WAIT_TIME` | `60` | Max seconds to wait for image (0 = infinite) |

## Troubleshooting

### Bot can't find images
- **Lower the confidence threshold** to `0.6` or `0.7`
- **Check resolution** - screenshots must match your current emulator resolution - I recommend using the provided custom MuMu resolution
- **Retake screenshots** if UI has changed, ideally with tool like Lightshot/Greenshot

### Wrong clicks / misalignment
- Make sure the emulator window is fully visible (not behind other windows)
- Don't move the emulator window while the bot is running

### Bot clicks too fast / too slow
- Adjust `CLICK_DELAY` and `CHECK_INTERVAL` values

### Multiple monitors
- The bot searches the entire primary screen by default
- Position your emulator on the primary monitor

## How It Works

1. **Screenshot Capture** - Uses PyAutoGUI to capture the screen
2. **Template Matching** - OpenCV's `cv2.matchTemplate()` finds the template image
3. **Confidence Check** - Only clicks if match confidence exceeds threshold
4. **Center Click** - Calculates center of matched region and clicks
5. `bot.py` works mainly for 'calibration' - if you are using a different MuMu resolution, you need to run this a few times to increase precision.
6. `bot2.py` is pre-made for the recommended MuMu resolution with exact coordinates for each step.

## File Structure

```
pogo-tools/
├── bot.py              # Calibration bot script
├── bot2.py             # Main bot script
├── requirements.txt    # Python dependencies
├── README.md           # This documentation
└── screens/            # Template images (you need to do your own screenshots)
    ├── part_1.png
    ├── part_2.png
    ├── part_3.png
    ├── part_4.png
    ├── part_5.png
    ├── part_6.png
    ├── part_7.png
    └── part_8.png
```