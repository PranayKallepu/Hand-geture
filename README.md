# Hand Gesture Volume & Brightness Control

Control your system volume and screen brightness using simple hand gestures via your webcam.

## Features

- **Volume Control**: Use your **Right Hand** (appears as Left in mirror view) to adjust system volume.
  - Pinch thumb and index finger to change volume.
- **Brightness Control**: Use your **Left Hand** (appears as Right in mirror view) to adjust screen brightness.
  - Pinch thumb and index finger to change brightness.
- **Live Feedback**: Visual lines and circles show the interaction distance.

## Prerequisites

- **Python 3.11** (Required for compatibility with dependencies).
- Webcam.
- Windows OS (for `pycaw` audio control).

## Installation

1. **Clone or Download** this repository.
2. **Run the Setup Script**:
    Double-click `run_setup.bat` (if available) or install dependencies manually:

    ```powershell
    pip install -r requirements.txt
    ```

    *(Note: Ensure you are using Python 3.11)*

## Quick Start

Double-click the **`run.bat`** file in the project folder.

### Manual Run

If you prefer running from the terminal:

1. Activate the virtual environment:

    ```powershell
    .venv311\Scripts\activate
    ```

2. Run the script:

    ```powershell
    python main.py
    ```

## Troubleshooting

- **"ModuleNotFoundError"**: Ensure you are using the correct virtual environment (`.venv311`).
- **Volume/Brightness not changing**: Ensure your hand is clearly visible and detection confidence is met.
- **Python Version**: This project is optimized for Python 3.11. Newer versions (like 3.14) may cause issues with audio libraries.

## Dependencies

- `opencv-python`
- `mediapipe`
- `screen-brightness-control`
- `pycaw`
- `comtypes`
- `numpy`
