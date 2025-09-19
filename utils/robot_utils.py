"""
Utility functions for robot operations

Common helper functions for robot calculations, file operations,
and system utilities.
"""

import os
import json
import time
import math


def calculate_distance(x1, y1, x2, y2):
    """
    Calculate Euclidean distance between two points
    
    Args:
        x1, y1 (float): First point coordinates
        x2, y2 (float): Second point coordinates
    
    Returns:
        float: Distance between points
    """
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)


def calculate_angle(x1, y1, x2, y2):
    """
    Calculate angle between two points in degrees
    
    Args:
        x1, y1 (float): First point coordinates
        x2, y2 (float): Second point coordinates
    
    Returns:
        float: Angle in degrees
    """
    return math.degrees(math.atan2(y2 - y1, x2 - x1))


def map_value(value, from_min, from_max, to_min, to_max):
    """
    Map a value from one range to another
    
    Args:
        value (float): Input value
        from_min, from_max (float): Input range
        to_min, to_max (float): Output range
    
    Returns:
        float: Mapped value
    """
    return (value - from_min) * (to_max - to_min) / (from_max - from_min) + to_min


def constrain(value, min_val, max_val):
    """
    Constrain a value between min and max bounds
    
    Args:
        value (float): Input value
        min_val (float): Minimum bound
        max_val (float): Maximum bound
    
    Returns:
        float: Constrained value
    """
    return max(min_val, min(value, max_val))


def load_config(config_file):
    """
    Load robot configuration from JSON file
    
    Args:
        config_file (str): Path to configuration file
    
    Returns:
        dict: Configuration dictionary
    """
    try:
        with open(config_file, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Configuration file {config_file} not found")
        return {}
    except json.JSONDecodeError as e:
        print(f"Error parsing configuration file: {e}")
        return {}


def save_config(config, config_file):
    """
    Save robot configuration to JSON file
    
    Args:
        config (dict): Configuration dictionary
        config_file (str): Path to configuration file
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving configuration file: {e}")
        return False


def log_message(message, log_file="robot.log"):
    """
    Log a message with timestamp
    
    Args:
        message (str): Message to log
        log_file (str): Log file path
    """
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}\n"
    
    try:
        with open(log_file, 'a') as f:
            f.write(log_entry)
    except Exception as e:
        print(f"Error writing to log file: {e}")


def check_gpio_permissions():
    """
    Check if the current user has GPIO permissions
    
    Returns:
        bool: True if GPIO access is available, False otherwise
    """
    try:
        import RPi.GPIO as GPIO
        GPIO.setmode(GPIO.BCM)
        return True
    except ImportError:
        print("RPi.GPIO not available - running in development mode")
        return False
    except Exception as e:
        print(f"GPIO permission error: {e}")
        print("Make sure to run with sudo or add user to gpio group")
        return False


def get_system_info():
    """
    Get basic system information
    
    Returns:
        dict: System information
    """
    info = {
        'platform': os.uname().sysname,
        'machine': os.uname().machine,
        'python_path': os.sys.executable,
        'working_directory': os.getcwd()
    }
    
    # Check if running on Raspberry Pi
    try:
        with open('/proc/cpuinfo', 'r') as f:
            cpuinfo = f.read()
            if 'Raspberry Pi' in cpuinfo:
                info['is_raspberry_pi'] = True
                # Extract Pi model info
                for line in cpuinfo.split('\n'):
                    if 'Model' in line:
                        info['pi_model'] = line.split(':')[1].strip()
                        break
            else:
                info['is_raspberry_pi'] = False
    except FileNotFoundError:
        info['is_raspberry_pi'] = False
    
    return info


def create_default_config():
    """
    Create a default robot configuration
    
    Returns:
        dict: Default configuration
    """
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
    
    return config


def validate_pin_number(pin):
    """
    Validate GPIO pin number for Raspberry Pi
    
    Args:
        pin (int): GPIO pin number
    
    Returns:
        bool: True if valid, False otherwise
    """
    # Valid BCM pin numbers for Raspberry Pi
    valid_pins = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]
    return pin in valid_pins


def format_sensor_data(sensor_readings):
    """
    Format sensor data for display
    
    Args:
        sensor_readings (dict): Raw sensor data
    
    Returns:
        str: Formatted string representation
    """
    formatted = "Sensor Readings:\n"
    formatted += "=" * 20 + "\n"
    
    if 'distance' in sensor_readings:
        distance = sensor_readings['distance']
        if distance:
            formatted += f"Distance: {distance:.1f} cm\n"
        else:
            formatted += "Distance: No reading\n"
    
    if 'light_level' in sensor_readings:
        light = "Bright" if sensor_readings['light_level'] else "Dark"
        formatted += f"Light: {light}\n"
    
    return formatted