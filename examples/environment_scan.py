#!/usr/bin/env python3
"""
Environment Scanning Example

Demonstrates environment scanning using servo and ultrasonic sensor.
The robot will scan its surroundings and report distances at different angles.
"""

import time
import sys
import os

# Add parent directory to path to import robot_control
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from robot_control import RobotBase
from utils import create_default_config


def main():
    """Demonstrate environment scanning"""
    print("Environment Scanning Example")
    print("=" * 30)
    
    # Create robot with servo enabled
    config = create_default_config()
    config['servo']['enabled'] = True
    
    robot = RobotBase(config)
    
    try:
        # Start the robot
        robot.start()
        
        print("Starting environment scan...")
        print("The robot will scan its surroundings using servo and ultrasonic sensor")
        print()
        
        # Perform scan
        scan_results = robot.scan_environment()
        
        if scan_results:
            print("Scan Results:")
            print("-" * 20)
            for angle, distance in scan_results.items():
                if distance:
                    print(f"Angle {angle:3d}°: {distance:6.1f} cm")
                else:
                    print(f"Angle {angle:3d}°: No reading")
            
            # Find the direction with the most clearance
            valid_readings = {angle: dist for angle, dist in scan_results.items() if dist is not None}
            if valid_readings:
                best_angle = max(valid_readings, key=valid_readings.get)
                best_distance = valid_readings[best_angle]
                print(f"\nBest direction: {best_angle}° with {best_distance:.1f}cm clearance")
                
                # Point servo towards best direction
                if robot.servo:
                    print(f"Pointing towards best direction ({best_angle}°)")
                    robot.servo.set_angle(best_angle)
                    time.sleep(2)
        else:
            print("Servo not available for scanning")
        
        print("\nScan completed!")
        
    except KeyboardInterrupt:
        print("\nStopping scan...")
    
    finally:
        # Always clean up
        robot.stop()


if __name__ == "__main__":
    main()