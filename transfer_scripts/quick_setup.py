#!/usr/bin/env python3
"""
Quick Setup Script for Raspberry Pi

This Python script provides an alternative to the bash script
for setting up the robot control environment on Raspberry Pi.
"""

import os
import sys
import subprocess
import json
from pathlib import Path


def print_status(message):
    """Print status message with formatting"""
    print(f"[INFO] {message}")


def print_error(message):
    """Print error message with formatting"""
    print(f"[ERROR] {message}")


def print_warning(message):
    """Print warning message with formatting"""
    print(f"[WARNING] {message}")


def check_gpio_available():
    """Check if GPIO is available on this system"""
    try:
        import RPi.GPIO as GPIO
        print_status("RPi.GPIO is available")
        return True
    except ImportError:
        print_warning("RPi.GPIO not available - installing...")
        return False


def install_gpio():
    """Install RPi.GPIO package"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "RPi.GPIO"])
        print_status("RPi.GPIO installed successfully")
        return True
    except subprocess.CalledProcessError:
        print_error("Failed to install RPi.GPIO")
        return False


def check_permissions():
    """Check GPIO permissions"""
    try:
        import grp
        gpio_group = grp.getgrnam('gpio')
        current_user = os.getenv('USER')
        
        if current_user in [member for member in gpio_group.gr_mem]:
            print_status("User has GPIO permissions")
            return True
        else:
            print_warning("User not in gpio group")
            return False
    except KeyError:
        print_warning("GPIO group not found")
        return False


def create_config_file():
    """Create a default configuration file"""
    config = {
        "motors": {
            "left": {
                "forward": 18,
                "backward": 19,
                "enable": 20
            },
            "right": {
                "forward": 21,
                "backward": 22,
                "enable": 23
            }
        },
        "sensors": {
            "ultrasonic": {
                "trigger_pin": 24,
                "echo_pin": 25
            },
            "light": {
                "pin": 26
            },
            "camera": {
                "enabled": False
            }
        },
        "servo": {
            "enabled": True,
            "pin": 12
        },
        "obstacle_threshold": 20,
        "default_speed": 70
    }
    
    config_path = Path("robot_config.json")
    try:
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        print_status(f"Configuration file created: {config_path.absolute()}")
        return True
    except Exception as e:
        print_error(f"Failed to create configuration file: {e}")
        return False


def test_import():
    """Test importing robot control modules"""
    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        from robot_control import RobotBase, MotorController, SensorInterface
        from utils import create_default_config, get_system_info
        
        print_status("All modules imported successfully")
        
        # Test creating robot instance
        config = create_default_config()
        robot = RobotBase(config)
        print_status("Robot instance created successfully")
        
        # Show system info
        sys_info = get_system_info()
        print_status(f"System: {sys_info['platform']} {sys_info['machine']}")
        if 'is_raspberry_pi' in sys_info:
            if sys_info['is_raspberry_pi']:
                print_status(f"Running on Raspberry Pi: {sys_info.get('pi_model', 'Unknown model')}")
            else:
                print_status("Not running on Raspberry Pi")
        
        robot.stop()
        return True
        
    except ImportError as e:
        print_error(f"Import failed: {e}")
        return False
    except Exception as e:
        print_error(f"Module test failed: {e}")
        return False


def main():
    """Main setup function"""
    print("Hambot Labs - Quick Setup Script")
    print("=" * 40)
    
    # Check if we're on Raspberry Pi
    try:
        with open('/proc/cpuinfo', 'r') as f:
            if 'Raspberry Pi' in f.read():
                print_status("Running on Raspberry Pi")
            else:
                print_warning("Not running on Raspberry Pi - some features may not work")
    except FileNotFoundError:
        print_warning("Cannot determine if running on Raspberry Pi")
    
    # Check and install GPIO
    if not check_gpio_available():
        if not install_gpio():
            print_error("GPIO setup failed")
            return False
    
    # Check permissions
    if not check_permissions():
        print_warning("To fix GPIO permissions, run:")
        print_warning("sudo usermod -a -G gpio $USER")
        print_warning("Then log out and log back in")
    
    # Create configuration file
    create_config_file()
    
    # Test imports
    if test_import():
        print_status("Setup completed successfully!")
        print_status("You can now run the example scripts:")
        print_status("python3 examples/basic_movement.py")
        print_status("python3 examples/obstacle_avoidance.py")
        return True
    else:
        print_error("Setup failed during module testing")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)