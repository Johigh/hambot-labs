#!/usr/bin/env python3
"""
Basic tests for robot control modules

Simple tests to verify functionality without requiring actual hardware.
"""

import sys
import os
import unittest

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from robot_control import RobotBase, MotorController, SensorInterface
from utils import create_default_config, validate_pin_number, map_value


class TestRobotControl(unittest.TestCase):
    """Test cases for robot control functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = create_default_config()
        self.robot = RobotBase(self.config)
    
    def tearDown(self):
        """Clean up after tests"""
        self.robot.stop()
    
    def test_robot_initialization(self):
        """Test robot initialization"""
        self.assertIsNotNone(self.robot)
        self.assertIsNotNone(self.robot.motors)
        self.assertIsNotNone(self.robot.sensors)
        self.assertFalse(self.robot.is_running)
    
    def test_robot_start_stop(self):
        """Test robot start and stop"""
        self.robot.start()
        self.assertTrue(self.robot.is_running)
        
        self.robot.stop()
        self.assertFalse(self.robot.is_running)
    
    def test_motor_controller_initialization(self):
        """Test motor controller initialization"""
        motor_controller = MotorController()
        self.assertIsNotNone(motor_controller)
        self.assertIsNotNone(motor_controller.motor_pins)
        motor_controller.cleanup()
    
    def test_sensor_interface_initialization(self):
        """Test sensor interface initialization"""
        sensor_interface = SensorInterface()
        self.assertIsNotNone(sensor_interface)
        self.assertIsNotNone(sensor_interface.ultrasonic)
        self.assertIsNotNone(sensor_interface.light)
        sensor_interface.cleanup()
    
    def test_configuration_loading(self):
        """Test configuration handling"""
        config = create_default_config()
        self.assertIn('motors', config)
        self.assertIn('sensors', config)
        self.assertIn('servo', config)


class TestUtilities(unittest.TestCase):
    """Test cases for utility functions"""
    
    def test_validate_pin_number(self):
        """Test GPIO pin validation"""
        self.assertTrue(validate_pin_number(18))
        self.assertTrue(validate_pin_number(24))
        self.assertFalse(validate_pin_number(1))
        self.assertFalse(validate_pin_number(30))
    
    def test_map_value(self):
        """Test value mapping function"""
        # Test standard mapping
        result = map_value(50, 0, 100, 0, 255)
        self.assertEqual(result, 127.5)
        
        # Test edge cases
        result = map_value(0, 0, 100, 0, 255)
        self.assertEqual(result, 0)
        
        result = map_value(100, 0, 100, 0, 255)
        self.assertEqual(result, 255)
    
    def test_create_default_config(self):
        """Test default configuration creation"""
        config = create_default_config()
        
        # Check required sections
        self.assertIn('motors', config)
        self.assertIn('sensors', config)
        self.assertIn('servo', config)
        
        # Check motor configuration
        self.assertIn('left', config['motors'])
        self.assertIn('right', config['motors'])
        
        # Check sensor configuration
        self.assertIn('ultrasonic', config['sensors'])
        self.assertIn('light', config['sensors'])


class TestRobotBehaviors(unittest.TestCase):
    """Test robot behavior methods"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config = create_default_config()
        self.robot = RobotBase(self.config)
        self.robot.start()
    
    def tearDown(self):
        """Clean up after tests"""
        self.robot.stop()
    
    def test_get_status(self):
        """Test robot status reporting"""
        status = self.robot.get_status()
        
        self.assertIn('is_running', status)
        self.assertIn('sensors', status)
        self.assertIn('obstacle_threshold', status)
        
        # Check sensor data structure
        sensor_data = status['sensors']
        self.assertIn('distance', sensor_data)
        self.assertIn('light_level', sensor_data)
        self.assertIn('is_dark', sensor_data)


def run_tests():
    """Run all tests"""
    print("Running Hambot Labs Robot Control Tests")
    print("=" * 40)
    
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test classes
    test_classes = [TestRobotControl, TestUtilities, TestRobotBehaviors]
    
    for test_class in test_classes:
        tests = unittest.TestLoader().loadTestsFromTestCase(test_class)
        test_suite.addTests(tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print("\n" + "=" * 40)
    if result.wasSuccessful():
        print("All tests passed!")
        return True
    else:
        print(f"Tests failed: {len(result.failures)} failures, {len(result.errors)} errors")
        return False


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)