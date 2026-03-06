# 2WD Robotics Control Console

A Python-based desktop application for controlling a 2-Wheel Drive (2WD) Bluetooth robot with a live camera feed. The application features a modern, dark-themed UI built with `customtkinter`.

## Features
- **Modern UI**: A sleek, dark-mode visual interface powered by CustomTkinter.
- **Multiple Control Schemes**: 
  - Keyboard Controls (WASD for movement, Arrow keys for servos)
  - Gamepad/Joystick Support (via Pygame)
- **Live Camera Feed**: Real-time video streaming integrated directly into the dashboard using OpenCV and Pillow.
- **Bluetooth Serial Communication**: Connect and send commands to HC-05/HC-06 Bluetooth modules or standard COM ports.

## Requirements
Ensure you have Python 3.x installed. You will need the following dependencies:

```bash
pip install customtkinter Pillow pygame opencv-python pyserial
```

## How to Run
1. Connect your Bluetooth module (e.g., HC-05) to your PC and note the COM port number.
2. (Optional) Connect a USB webcam or use your built-in webcam for the camera feed.
3. (Optional) Connect a USB Gamepad for joystick controls.
4. Run the main application script:

```bash
python car2.py
```

## Controls Breakdown
- **W / A / S / D**: Forward, Left, Backward, Right
- **Arrow Keys**: Servo Up/Down/Left/Right
- **C**: Toggle Camera Feed On/Off
- **Gamepad Left Stick**: Analog movement control

## Files Included
- `car.py`: The original legacy Tkinter-based control script.
- `car2.py`: The completely overhauled modern CustomTkinter control console (Recommended).
