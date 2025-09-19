#!/usr/bin/env python3
"""
Obstacle Avoidance Example

Demonstrates robot obstacle avoidance using ultrasonic sensor.
The robot will move forward and automatically avoid obstacles.
"""

import time
import sys
import os

# Add parent directory to path to import robot_control
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from robot_control import RobotBase
from utils import create_default_config, format_sensor_data


def main():
    """Demonstrate obstacle avoidance behavior"""
    print("Obstacle Avoidance Example")
    print("=" * 30)
    
    # Create robot with default configuration
    config = create_default_config()
    config['obstacle_threshold'] = 15  # Stop when object is within 15cm
    
    robot = RobotBase(config)
    
    try:
        # Start the robot
        robot.start()
        
        print("Starting obstacle avoidance mode...")
        print("The robot will move forward and avoid obstacles")
        print("Press Ctrl+C to stop")
        print()
        
        while robot.is_running:
            # Get sensor readings
            status = robot.get_status()
            sensor_data = status['sensors']
            
            print(f"\r{format_sensor_data(sensor_data).replace(chr(10), ' | ')}", end='', flush=True)
            
            # Check for obstacles and avoid them
            if not robot.avoid_obstacles():
                # No obstacle detected, move forward
                robot.move_forward(speed=60)
            
            time.sleep(0.2)  # Small delay between readings
        
    except KeyboardInterrupt:
        print("\nStopping robot...")
    
    finally:
        # Always clean up
        robot.stop()


if __name__ == "__main__":
    main()