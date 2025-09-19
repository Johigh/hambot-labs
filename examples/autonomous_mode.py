#!/usr/bin/env python3
"""
Autonomous Mode Example

Demonstrates fully autonomous robot operation with obstacle avoidance.
The robot will operate independently for a specified duration.
"""

import time
import sys
import os

# Add parent directory to path to import robot_control
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from robot_control import RobotBase
from utils import create_default_config, get_system_info


def main():
    """Demonstrate autonomous robot operation"""
    print("Autonomous Mode Example")
    print("=" * 30)
    
    # Show system information
    sys_info = get_system_info()
    print(f"Platform: {sys_info['platform']}")
    print(f"Machine: {sys_info['machine']}")
    if 'is_raspberry_pi' in sys_info:
        print(f"Raspberry Pi: {sys_info['is_raspberry_pi']}")
        if sys_info['is_raspberry_pi'] and 'pi_model' in sys_info:
            print(f"Pi Model: {sys_info['pi_model']}")
    print()
    
    # Create robot with default configuration
    config = create_default_config()
    config['obstacle_threshold'] = 20  # 20cm obstacle threshold
    config['default_speed'] = 60       # Moderate speed
    
    robot = RobotBase(config)
    
    try:
        # Start the robot
        robot.start()
        
        print("Starting autonomous mode...")
        print("The robot will operate independently for 30 seconds")
        print("It will move forward and automatically avoid obstacles")
        print("Press Ctrl+C to stop early")
        print()
        
        # Run autonomous mode for 30 seconds
        robot.autonomous_mode(duration=30)
        
        print("Autonomous mode completed successfully!")
        
        # Show final status
        final_status = robot.get_status()
        print(f"\nFinal Status:")
        print(f"Running: {final_status['is_running']}")
        print(f"Distance reading: {final_status['sensors']['distance']:.1f}cm" 
              if final_status['sensors']['distance'] else "Distance: No reading")
        print(f"Light level: {'Bright' if final_status['sensors']['light_level'] else 'Dark'}")
        
    except KeyboardInterrupt:
        print("\nAutonomous mode interrupted by user")
    
    finally:
        # Always clean up
        robot.stop()


if __name__ == "__main__":
    main()