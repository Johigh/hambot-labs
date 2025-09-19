"""
Sensor Interface Module for Robot

Provides interfaces for common sensors used in robotics:
- Ultrasonic distance sensors
- Camera/vision sensors
- IMU/gyroscope sensors
- Light sensors
"""

import time
try:
    import RPi.GPIO as GPIO
except ImportError:
    # Mock GPIO for development/testing
    class MockGPIO:
        BCM = "BCM"
        OUT = "OUT"
        IN = "IN"
        HIGH = 1
        LOW = 0
        
        @staticmethod
        def setmode(mode): pass
        @staticmethod
        def setup(pin, mode): pass
        @staticmethod
        def output(pin, state): pass
        @staticmethod
        def input(pin): return 0
        @staticmethod
        def cleanup(): pass
    
    GPIO = MockGPIO()


class UltrasonicSensor:
    """Interface for HC-SR04 ultrasonic distance sensor"""
    
    def __init__(self, trigger_pin=24, echo_pin=25):
        """
        Initialize ultrasonic sensor
        
        Args:
            trigger_pin (int): GPIO pin for trigger
            echo_pin (int): GPIO pin for echo
        """
        self.trigger_pin = trigger_pin
        self.echo_pin = echo_pin
        
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(trigger_pin, GPIO.OUT)
        GPIO.setup(echo_pin, GPIO.IN)
    
    def get_distance(self):
        """
        Get distance measurement in centimeters
        
        Returns:
            float: Distance in centimeters, or None if reading failed
        """
        # Check if we're using mock GPIO (development environment)
        if hasattr(GPIO, '__class__') and 'Mock' in GPIO.__class__.__name__:
            # Return mock distance reading for testing
            import random
            return random.uniform(10, 50)  # Random distance between 10-50cm
        
        try:
            # Send trigger pulse
            GPIO.output(self.trigger_pin, GPIO.HIGH)
            time.sleep(0.00001)  # 10 microseconds
            GPIO.output(self.trigger_pin, GPIO.LOW)
            
            # Measure echo pulse duration
            start_time = time.time()
            while GPIO.input(self.echo_pin) == GPIO.LOW:
                start_time = time.time()
                if time.time() - start_time > 0.1:  # Timeout
                    return None
            
            end_time = time.time()
            while GPIO.input(self.echo_pin) == GPIO.HIGH:
                end_time = time.time()
                if end_time - start_time > 0.1:  # Timeout
                    return None
            
            # Calculate distance (speed of sound = 34300 cm/s)
            duration = end_time - start_time
            distance = (duration * 34300) / 2
            
            return distance
        except Exception as e:
            print(f"Error reading ultrasonic sensor: {e}")
            return None


class CameraSensor:
    """Interface for camera/vision functionality"""
    
    def __init__(self):
        """Initialize camera sensor"""
        self.camera = None
        try:
            import picamera
            self.camera = picamera.PiCamera()
        except ImportError:
            print("PiCamera not available - using mock camera")
    
    def capture_image(self, filename='image.jpg'):
        """
        Capture an image
        
        Args:
            filename (str): Filename to save image
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            if self.camera:
                self.camera.capture(filename)
                return True
            else:
                print(f"Mock: Would capture image to {filename}")
                return True
        except Exception as e:
            print(f"Error capturing image: {e}")
            return False
    
    def start_preview(self):
        """Start camera preview"""
        if self.camera:
            self.camera.start_preview()
    
    def stop_preview(self):
        """Stop camera preview"""
        if self.camera:
            self.camera.stop_preview()
    
    def cleanup(self):
        """Clean up camera resources"""
        if self.camera:
            self.camera.close()


class LightSensor:
    """Interface for light detection using photoresistor"""
    
    def __init__(self, pin=26):
        """
        Initialize light sensor
        
        Args:
            pin (int): GPIO pin connected to light sensor
        """
        self.pin = pin
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(pin, GPIO.IN)
    
    def get_light_level(self):
        """
        Get light level reading
        
        Returns:
            int: Light level (0 = dark, 1 = light)
        """
        # Check if we're using mock GPIO (development environment)
        if hasattr(GPIO, '__class__') and 'Mock' in GPIO.__class__.__name__:
            # Return mock light reading for testing
            import random
            return random.choice([0, 1])
        
        return GPIO.input(self.pin)
    
    def is_dark(self):
        """
        Check if environment is dark
        
        Returns:
            bool: True if dark, False if light
        """
        return self.get_light_level() == 0


class SensorInterface:
    """Combined interface for all sensors"""
    
    def __init__(self, sensor_config=None):
        """
        Initialize sensor interface
        
        Args:
            sensor_config (dict): Configuration for sensors
        """
        self.config = sensor_config or {}
        
        # Initialize sensors based on configuration
        if 'ultrasonic' in self.config:
            config = self.config['ultrasonic']
            self.ultrasonic = UltrasonicSensor(
                config.get('trigger_pin', 24),
                config.get('echo_pin', 25)
            )
        else:
            self.ultrasonic = UltrasonicSensor()
        
        if 'camera' in self.config and self.config['camera'].get('enabled', False):
            self.camera = CameraSensor()
        else:
            self.camera = None
        
        if 'light' in self.config:
            self.light = LightSensor(self.config['light'].get('pin', 26))
        else:
            self.light = LightSensor()
    
    def get_sensor_readings(self):
        """
        Get readings from all sensors
        
        Returns:
            dict: Dictionary containing all sensor readings
        """
        readings = {}
        
        # Ultrasonic distance
        distance = self.ultrasonic.get_distance()
        readings['distance'] = distance
        
        # Light level
        readings['light_level'] = self.light.get_light_level()
        readings['is_dark'] = self.light.is_dark()
        
        return readings
    
    def cleanup(self):
        """Clean up all sensor resources"""
        if self.camera:
            self.camera.cleanup()
        GPIO.cleanup()