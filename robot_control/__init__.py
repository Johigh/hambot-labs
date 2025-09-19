"""
Hambot Labs Robot Control Library

This package provides modules for controlling robot functionality on Raspberry Pi.
Includes motor control, sensor interfaces, and communication utilities.
"""

__version__ = "1.0.0"
__author__ = "Hambot Labs"

# Import main modules for easy access
from .motor_control import MotorController
from .sensor_interface import SensorInterface
from .robot_base import RobotBase

__all__ = ['MotorController', 'SensorInterface', 'RobotBase']