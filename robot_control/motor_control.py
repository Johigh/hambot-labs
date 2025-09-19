"""
Motor Control Module for Robot

Provides interface for controlling DC motors, servo motors, and stepper motors
commonly used in robotics projects with Raspberry Pi.
"""

import time
try:
    import RPi.GPIO as GPIO
except ImportError:
    # Mock GPIO for development/testing environments
    class MockGPIO:
        BCM = "BCM"
        OUT = "OUT"
        HIGH = 1
        LOW = 0
        
        @staticmethod
        def setmode(mode): pass
        @staticmethod
        def setup(pin, mode): pass
        @staticmethod
        def output(pin, state): pass
        @staticmethod
        def cleanup(): pass
        @staticmethod
        def PWM(pin, frequency): 
            return MockPWM()
    
    class MockPWM:
        def start(self, duty_cycle): pass
        def ChangeDutyCycle(self, duty_cycle): pass
        def stop(self): pass
    
    GPIO = MockGPIO()


class MotorController:
    """Controller for DC motors using GPIO pins"""
    
    def __init__(self, motor_pins=None):
        """
        Initialize motor controller
        
        Args:
            motor_pins (dict): Dictionary mapping motor names to pin configurations
                              e.g., {'left': {'forward': 18, 'backward': 19, 'enable': 20}}
        """
        self.motor_pins = motor_pins or {
            'left': {'forward': 18, 'backward': 19, 'enable': 20},
            'right': {'forward': 21, 'backward': 22, 'enable': 23}
        }
        self.pwm_objects = {}
        self._setup_gpio()
    
    def _setup_gpio(self):
        """Setup GPIO pins for motor control"""
        GPIO.setmode(GPIO.BCM)
        
        for motor_name, pins in self.motor_pins.items():
            GPIO.setup(pins['forward'], GPIO.OUT)
            GPIO.setup(pins['backward'], GPIO.OUT)
            GPIO.setup(pins['enable'], GPIO.OUT)
            
            # Setup PWM for speed control
            pwm = GPIO.PWM(pins['enable'], 1000)  # 1kHz frequency
            pwm.start(0)
            self.pwm_objects[motor_name] = pwm
    
    def move_forward(self, motor='both', speed=100):
        """
        Move motor(s) forward
        
        Args:
            motor (str): 'left', 'right', or 'both'
            speed (int): Speed percentage (0-100)
        """
        motors = [motor] if motor != 'both' else list(self.motor_pins.keys())
        
        for m in motors:
            if m in self.motor_pins:
                pins = self.motor_pins[m]
                GPIO.output(pins['forward'], GPIO.HIGH)
                GPIO.output(pins['backward'], GPIO.LOW)
                self.pwm_objects[m].ChangeDutyCycle(speed)
    
    def move_backward(self, motor='both', speed=100):
        """
        Move motor(s) backward
        
        Args:
            motor (str): 'left', 'right', or 'both'
            speed (int): Speed percentage (0-100)
        """
        motors = [motor] if motor != 'both' else list(self.motor_pins.keys())
        
        for m in motors:
            if m in self.motor_pins:
                pins = self.motor_pins[m]
                GPIO.output(pins['forward'], GPIO.LOW)
                GPIO.output(pins['backward'], GPIO.HIGH)
                self.pwm_objects[m].ChangeDutyCycle(speed)
    
    def turn_left(self, speed=100):
        """Turn robot left by moving right motor forward and left motor backward"""
        self.move_forward('right', speed)
        self.move_backward('left', speed)
    
    def turn_right(self, speed=100):
        """Turn robot right by moving left motor forward and right motor backward"""
        self.move_forward('left', speed)
        self.move_backward('right', speed)
    
    def stop(self, motor='both'):
        """
        Stop motor(s)
        
        Args:
            motor (str): 'left', 'right', or 'both'
        """
        motors = [motor] if motor != 'both' else list(self.motor_pins.keys())
        
        for m in motors:
            if m in self.motor_pins:
                pins = self.motor_pins[m]
                GPIO.output(pins['forward'], GPIO.LOW)
                GPIO.output(pins['backward'], GPIO.LOW)
                self.pwm_objects[m].ChangeDutyCycle(0)
    
    def cleanup(self):
        """Clean up GPIO resources"""
        for pwm in self.pwm_objects.values():
            pwm.stop()
        GPIO.cleanup()


class ServoController:
    """Controller for servo motors"""
    
    def __init__(self, servo_pin=12):
        """
        Initialize servo controller
        
        Args:
            servo_pin (int): GPIO pin connected to servo
        """
        self.servo_pin = servo_pin
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(servo_pin, GPIO.OUT)
        self.servo = GPIO.PWM(servo_pin, 50)  # 50Hz for servo
        self.servo.start(0)
    
    def set_angle(self, angle):
        """
        Set servo to specific angle
        
        Args:
            angle (float): Angle in degrees (0-180)
        """
        if 0 <= angle <= 180:
            duty_cycle = 2 + (angle / 18)  # Convert angle to duty cycle
            self.servo.ChangeDutyCycle(duty_cycle)
            time.sleep(0.5)
            self.servo.ChangeDutyCycle(0)  # Stop signal to prevent jitter
    
    def cleanup(self):
        """Clean up servo resources"""
        self.servo.stop()
        GPIO.cleanup()