"""Day 4 - your first ROS 2 node: publishes a String on /chatter twice a second."""
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class Talker(Node):
    def __init__(self):
        super().__init__('talker')                                # node name
        self.pub = self.create_publisher(String, 'chatter', 10)  # topic, queue size
        self.count = 0
        self.create_timer(0.5, self.tick)                         # call tick() every 0.5 s

    def tick(self):
        msg = String()
        msg.data = f'Hello robots! #{self.count}'
        self.pub.publish(msg)
        self.get_logger().info(f'Published: {msg.data}')
        self.count += 1


def main():
    rclpy.init()
    node = Talker()
    try:
        rclpy.spin(node)          # keep running callbacks until Ctrl+C
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
