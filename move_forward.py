from robot_systems.robot import HamBot
import time
import sys

bot = HamBot(lidar_enabled=False, camera_enabled=False)


def move_foward(bot):
    # while(get_encoder_reading !=  20, 20):
# Move forward for 2 seconds
        time.sleep(1)
        bot.set_left_motor_speed(48.5)   # left motor reversed
        bot.set_right_motor_speed(48)   # right motor forward
        time.sleep(3)

        bot.set_left_motor_speed(16)    #left motor move for rotation
        bot.set_right_motor_speed(-17)   #right motor move back for rotation
        time.sleep(2)

        bot.set_left_motor_speed(0) #reset left motor
        bot.set_right_motor_speed(0) #reset right motor
        time.sleep(2)

        time.sleep(1)
        bot.set_left_motor_speed(58.5)   # left motor reversed
        bot.set_right_motor_speed(58)   # right motor forward
        time.sleep(6)

        bot.set_left_motor_speed(0) #reset left motor
        bot.set_right_motor_speed(0) #reset right motor
        time.sleep(2)

        bot.set_left_motor_speed(40) #possible curve?
        bot.set_right_motor_speed(22)
        time.sleep(6)

        bot.set_left_motor_speed(0) #reset left motor
        bot.set_right_motor_speed(0) #reset right motor
        time.sleep(2)

        bot.stop_motors()

sys.exit()




#