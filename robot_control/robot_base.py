"""
Robot Base Class

Main robot controller that combines motor control and sensor interfaces
to provide high-level robot functionality.
"""

import time
from .motor_control import MotorController, ServoController
from .sensor_interface import SensorInterface


class RobotBase:
    """Main robot controller class"""
    
    def __init__(self, config=None):
        """
        Initialize robot with configuration
        
        Args:
            config (dict): Robot configuration including motor pins and sensor settings
        """
        self.config = config or {}
        
        # Initialize motor controller
        motor_config = self.config.get('motors', None)
        self.motors = MotorController(motor_config)
        
        # Initialize sensor interface
        sensor_config = self.config.get('sensors', {})
        self.sensors = SensorInterface(sensor_config)
        
        # Initialize servo if configured
        servo_config = self.config.get('servo', {})
        if servo_config.get('enabled', False):
            self.servo = ServoController(servo_config.get('pin', 12))
        else:
            self.servo = None
        
        # Robot state
        self.is_running = False
        self.obstacle_threshold = self.config.get('obstacle_threshold', 20)  # cm
    
    def start(self):
        """Start the robot"""
        self.is_running = True
        print("Robot started")
    
    def stop(self):
        """Stop the robot and clean up resources"""
        self.is_running = False
        self.motors.stop()
        self.motors.cleanup()
        self.sensors.cleanup()
        if self.servo:
            self.servo.cleanup()
        print("Robot stopped")
    
    def move_forward(self, speed=100, duration=None):
        """
        Move robot forward
        
        Args:
            speed (int): Speed percentage (0-100)
            duration (float): Duration in seconds, None for continuous
        """
        self.motors.move_forward(speed=speed)
        if duration:
            time.sleep(duration)
            self.motors.stop()
    
    def move_backward(self, speed=100, duration=None):
        """
        Move robot backward
        
        Args:
            speed (int): Speed percentage (0-100)
            duration (float): Duration in seconds, None for continuous
        """
        self.motors.move_backward(speed=speed)
        if duration:
            time.sleep(duration)
            self.motors.stop()
    
    def turn_left(self, speed=100, duration=None):
        """
        Turn robot left
        
        Args:
            speed (int): Speed percentage (0-100)
            duration (float): Duration in seconds, None for continuous
        """
        self.motors.turn_left(speed=speed)
        if duration:
            time.sleep(duration)
            self.motors.stop()
    
    def turn_right(self, speed=100, duration=None):
        """
        Turn robot right
        
        Args:
            speed (int): Speed percentage (0-100)
            duration (float): Duration in seconds, None for continuous
        """
        self.motors.turn_right(speed=speed)
        if duration:
            time.sleep(duration)
            self.motors.stop()
    
    def avoid_obstacles(self):
        """
        Basic obstacle avoidance behavior
        
        Returns:
            bool: True if obstacle detected and avoided, False otherwise
        """
        distance = self.sensors.ultrasonic.get_distance()
        
        if distance and distance < self.obstacle_threshold:
            print(f"Obstacle detected at {distance:.1f}cm - avoiding")
            
            # Stop and back up
            self.motors.stop()
            time.sleep(0.1)
            self.move_backward(speed=50, duration=0.5)
            
            # Turn right to avoid obstacle
            self.turn_right(speed=50, duration=1.0)
            
            return True
        
        return False
    
    def autonomous_mode(self, duration=60):
        """
        Run robot in autonomous mode with obstacle avoidance
        
        Args:
            duration (float): Duration to run in seconds
        """
        print(f"Starting autonomous mode for {duration} seconds")
        start_time = time.time()
        
        while self.is_running and (time.time() - start_time) < duration:
            # Check for obstacles
            if not self.avoid_obstacles():
                # No obstacle, move forward
                self.move_forward(speed=70)
            
            time.sleep(0.1)  # Small delay for sensor readings
        
        self.motors.stop()
        print("Autonomous mode completed")
    
    def scan_environment(self):
        """
        Scan environment using servo and ultrasonic sensor
        
        Returns:
            dict: Distance readings at different angles
        """
        if not self.servo:
            print("Servo not configured for scanning")
            return {}
        
        readings = {}
        angles = [0, 45, 90, 135, 180]
        
        for angle in angles:
            self.servo.set_angle(angle)
            time.sleep(0.5)  # Wait for servo to move
            distance = self.sensors.ultrasonic.get_distance()
            readings[angle] = distance
            print(f"Angle {angle}°: {distance:.1f}cm" if distance else f"Angle {angle}°: No reading")
        
        # Return to center position
        self.servo.set_angle(90)
        
        return readings
    
    def follow_light(self):
        """
        Simple light-following behavior
        """
        if self.sensors.light.is_dark():
            # It's dark, search for light by turning
            self.turn_right(speed=30, duration=0.5)
        else:
            # Light detected, move forward
            self.move_forward(speed=50, duration=0.5)
    
    def get_status(self):
        """
        Get current robot status
        
        Returns:
            dict: Status information including sensor readings
        """
        sensor_readings = self.sensors.get_sensor_readings()
        
        status = {
            'is_running': self.is_running,
            'sensors': sensor_readings,
            'obstacle_threshold': self.obstacle_threshold
        }
        
        return status