"""Day 5 - autonomous explorer for ROSBot.

Listens to /distance (from the ESP32) and publishes /cmd_vel:
drive forward, and when something is too close, spin for a random time.

    ros2 run workshop_bot wanderer --ros-args -p speed:=0.15 -p safe_distance:=30.0
"""
import random

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_msgs.msg import Float32


class Wanderer(Node):
    def __init__(self):
        super().__init__('wanderer')
        self.declare_parameter('speed', 0.15)          # m/s forward
        self.declare_parameter('turn_speed', 1.5)      # rad/s while avoiding
        self.declare_parameter('safe_distance', 30.0)  # cm

        self.distance = None
        self.turn_until = 0.0
        self.turn_dir = 1.0

        self.create_subscription(Float32, 'distance', self.on_distance, 10)
        self.cmd_pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_timer(0.1, self.step)              # 10 Hz control loop
        self.get_logger().info('Wanderer started - waiting for /distance ...')

    def on_distance(self, msg):
        self.distance = msg.data

    def step(self):
        speed = self.get_parameter('speed').value
        turn = self.get_parameter('turn_speed').value
        safe = self.get_parameter('safe_distance').value
        now = self.get_clock().now().nanoseconds / 1e9

        cmd = Twist()
        if self.distance is None:
            pass                                       # no sensor data yet: stay still
        elif now < self.turn_until:
            cmd.angular.z = turn * self.turn_dir       # still turning away
        elif 0 < self.distance < safe:                 # -1 means "no echo" = far away
            self.turn_until = now + random.uniform(0.6, 1.4)
            self.turn_dir = random.choice([-1.0, 1.0])
            cmd.angular.z = turn * self.turn_dir
            self.get_logger().info(f'Obstacle at {self.distance:.0f} cm - turning')
        else:
            cmd.linear.x = speed
        self.cmd_pub.publish(cmd)

    def stop(self):
        self.cmd_pub.publish(Twist())


def main():
    rclpy.init()
    node = Wanderer()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
