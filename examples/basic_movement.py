#!/usr/bin/env python3
"""
Basic Robot Movement Example

Demonstrates basic robot movement capabilities including:
- Forward/backward movement
- Turning left/right
- Stopping
"""

import time
import sys
import os

# Add parent directory to path to import robot_control
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from robot_control import RobotBase
from utils import create_default_config


def main():
    """Demonstrate basic robot movements"""
    print("Basic Robot Movement Example")
    print("=" * 30)
    
    # Create robot with default configuration
    config = create_default_config()
    robot = RobotBase(config)
    
    try:
        # Start the robot
        robot.start()
        
        print("Moving forward for 2 seconds...")
        robot.move_forward(speed=50, duration=2)
        
        print("Turning right for 1 second...")
        robot.turn_right(speed=50, duration=1)
        
        print("Moving forward for 2 seconds...")
        robot.move_forward(speed=50, duration=2)
        
        print("Turning left for 1 second...")
        robot.turn_left(speed=50, duration=1)
        
        print("Moving backward for 2 seconds...")
        robot.move_backward(speed=50, duration=2)
        
        print("Movement sequence completed!")
        
    except KeyboardInterrupt:
        print("\nStopping robot...")
    
    finally:
        # Always clean up
        robot.stop()


if __name__ == "__main__":
    main()