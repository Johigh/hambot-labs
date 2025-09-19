# Hambot Labs - Robot Control Library

Python library for controlling robots on Raspberry Pi. This repository contains modules for motor control, sensor interfacing, and autonomous robot behavior that can be easily transferred to and run on a Raspberry Pi.

## Features

- **Motor Control**: Support for DC motors, servo motors, and stepper motors
- **Sensor Integration**: Ultrasonic distance sensors, light sensors, and camera interfaces
- **Autonomous Behaviors**: Obstacle avoidance, environment scanning, and light following
- **Easy Deployment**: Scripts for transferring code to Raspberry Pi
- **Modular Design**: Clean, extensible architecture for robot functionality

## Project Structure

```
hambot-labs/
├── robot_control/          # Core robot control modules
│   ├── __init__.py
│   ├── motor_control.py    # Motor control classes
│   ├── sensor_interface.py # Sensor interface classes
│   └── robot_base.py       # Main robot controller
├── utils/                  # Utility functions
│   ├── __init__.py
│   └── robot_utils.py      # Helper functions and utilities
├── examples/               # Example scripts
│   ├── basic_movement.py   # Basic robot movement demo
│   ├── obstacle_avoidance.py # Obstacle avoidance demo
│   ├── environment_scan.py # Environment scanning demo
│   └── autonomous_mode.py  # Autonomous operation demo
├── transfer_scripts/       # Deployment scripts
│   ├── deploy_to_pi.sh     # Bash script for file transfer
│   └── quick_setup.py      # Python setup script
├── tests/                  # Test files
│   └── test_robot_control.py # Unit tests
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/Johigh/hambot-labs.git
cd hambot-labs
```

### 2. Install Dependencies (on Raspberry Pi)

```bash
pip3 install -r requirements.txt
```

### 3. Run Quick Setup

```bash
python3 transfer_scripts/quick_setup.py
```

### 4. Try the Examples

```bash
# Basic movement
python3 examples/basic_movement.py

# Obstacle avoidance
python3 examples/obstacle_avoidance.py

# Environment scanning
python3 examples/environment_scan.py

# Full autonomous mode
python3 examples/autonomous_mode.py
```

## Hardware Requirements

### Basic Setup
- Raspberry Pi (3B+ or 4 recommended)
- MicroSD card (16GB+)
- DC motors (2x for differential drive)
- Motor driver board (L298N or similar)
- Ultrasonic sensor (HC-SR04)
- Jumper wires and breadboard

### Optional Components
- Servo motor for sensor scanning
- Light sensor (photoresistor)
- Pi Camera module
- Battery pack for mobile operation

## Pin Configuration

Default GPIO pin assignments (can be customized in configuration):

### Motors
- Left Motor: Forward=18, Backward=19, Enable=20
- Right Motor: Forward=21, Backward=22, Enable=23

### Sensors
- Ultrasonic: Trigger=24, Echo=25
- Light Sensor: Pin=26
- Servo: Pin=12

## Usage Examples

### Basic Robot Control

```python
from robot_control import RobotBase
from utils import create_default_config

# Create robot with default configuration
config = create_default_config()
robot = RobotBase(config)

# Start the robot
robot.start()

# Move forward for 2 seconds
robot.move_forward(speed=50, duration=2)

# Turn right
robot.turn_right(speed=50, duration=1)

# Stop and clean up
robot.stop()
```

### Sensor Reading

```python
from robot_control import SensorInterface

sensors = SensorInterface()

# Get distance reading
distance = sensors.ultrasonic.get_distance()
print(f"Distance: {distance}cm")

# Check light level
if sensors.light.is_dark():
    print("It's dark!")

# Get all sensor readings
readings = sensors.get_sensor_readings()
print(readings)

sensors.cleanup()
```

### Autonomous Operation

```python
from robot_control import RobotBase
from utils import create_default_config

config = create_default_config()
robot = RobotBase(config)

robot.start()

# Run autonomous mode for 60 seconds
robot.autonomous_mode(duration=60)

robot.stop()
```

## Deployment to Raspberry Pi

### Method 1: Using the Deploy Script

```bash
# Make sure you can SSH to your Pi
./transfer_scripts/deploy_to_pi.sh
```

### Method 2: Manual Transfer

```bash
# Copy files to Pi
scp -r robot_control utils examples pi@YOUR_PI_IP:/home/pi/hambot-labs/

# SSH to Pi and run setup
ssh pi@YOUR_PI_IP
cd /home/pi/hambot-labs
python3 transfer_scripts/quick_setup.py
```

## Configuration

Robot behavior can be customized by modifying the configuration:

```python
config = {
    "motors": {
        "left": {"forward": 18, "backward": 19, "enable": 20},
        "right": {"forward": 21, "backward": 22, "enable": 23}
    },
    "sensors": {
        "ultrasonic": {"trigger_pin": 24, "echo_pin": 25},
        "light": {"pin": 26}
    },
    "obstacle_threshold": 20,  # cm
    "default_speed": 70        # percentage
}
```

## Testing

Run the test suite to verify functionality:

```bash
python3 tests/test_robot_control.py
```

## Troubleshooting

### GPIO Permissions
If you get permission errors:
```bash
sudo usermod -a -G gpio $USER
# Log out and log back in
```

### Module Import Issues
Make sure you're in the correct directory and Python path is set:
```bash
export PYTHONPATH="${PYTHONPATH}:/home/pi/hambot-labs"
```

### Hardware Issues
- Check all wiring connections
- Verify power supply is adequate
- Test individual components separately

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is for educational use as part of CDA4621 Lab Project.

## Support

For issues and questions, please create an issue in the GitHub repository.
