"""Day 5 - drive ROSBot with the orange ball (OpenCV + ROS 2).

mode:=joystick  The laptop webcam watches you. Hold the orange ball up:
                ball high = forward, low = back, left/right = turn,
                centre = stop. (Same idea as projects/ball_control/ball_robot.py,
                but it publishes /cmd_vel instead of writing to a serial port.)
mode:=follow    A camera ON the robot (e.g. a phone running an "IP webcam" app,
                camera:=http://PHONE_IP:8080/video). The robot turns to face
                the ball and drives up to it; with no ball in view it spins
                slowly to search.

    ros2 run workshop_bot ball_tracker --ros-args -p mode:=joystick -p camera:=0
"""
import cv2
import numpy as np
import rclpy
from geometry_msgs.msg import Twist
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.node import Node


def deadzone(v, dz=0.15):
    """0 inside the dead zone, then scale smoothly up to +-1."""
    if abs(v) < dz:
        return 0.0
    return (v - dz * np.sign(v)) / (1.0 - dz)


class BallTracker(Node):
    def __init__(self):
        super().__init__('ball_tracker')
        # camera: webcam index (0, 1, ...) or a stream URL; dynamic typing accepts both
        self.declare_parameter('camera', '0', ParameterDescriptor(dynamic_typing=True))
        self.declare_parameter('mode', 'joystick')       # 'joystick' or 'follow'
        self.declare_parameter('hsv_low', [5, 100, 100])     # orange, tune for your light
        self.declare_parameter('hsv_high', [25, 255, 255])
        self.declare_parameter('max_linear', 0.25)       # m/s
        self.declare_parameter('max_angular', 2.0)       # rad/s
        self.declare_parameter('target_radius', 60.0)    # px: follow mode stops at this size
        self.declare_parameter('show', True)             # show the camera window

        cam = str(self.get_parameter('camera').value)
        self.cap = cv2.VideoCapture(int(cam) if cam.isdigit() else cam)
        if not self.cap.isOpened():
            self.get_logger().error(f'Could not open camera "{cam}"')

        self.kernel = np.ones((5, 5), np.uint8)
        self.pub = self.create_publisher(Twist, 'cmd_vel', 10)
        self.create_timer(1.0 / 20.0, self.step)         # 20 frames per second

    def find_ball(self, frame):
        low = np.array(self.get_parameter('hsv_low').value, dtype=np.uint8)
        high = np.array(self.get_parameter('hsv_high').value, dtype=np.uint8)
        hsv = cv2.cvtColor(cv2.GaussianBlur(frame, (11, 11), 0), cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, low, high)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self.kernel)
        mask = cv2.dilate(mask, self.kernel, iterations=2)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None, mask
        (x, y), r = cv2.minEnclosingCircle(max(contours, key=cv2.contourArea))
        return ((x, y, r) if r > 10 else None), mask

    def step(self):
        ok, frame = self.cap.read()
        if not ok:
            return
        mode = self.get_parameter('mode').value
        max_lin = self.get_parameter('max_linear').value
        max_ang = self.get_parameter('max_angular').value
        if mode == 'joystick':
            frame = cv2.flip(frame, 1)                   # mirror, so it feels natural
        h, w = frame.shape[:2]

        ball, mask = self.find_ball(frame)
        cmd = Twist()
        if ball:
            x, y, r = ball
            dx = (x - w / 2) / (w / 2)                   # -1 (left) ... +1 (right)
            dy = (h / 2 - y) / (h / 2)                   # -1 (bottom) ... +1 (top)
            if mode == 'joystick':
                cmd.linear.x = deadzone(dy) * max_lin
                cmd.angular.z = -deadzone(dx) * max_ang  # ROS: positive z = turn left
            else:
                target = self.get_parameter('target_radius').value
                cmd.angular.z = -dx * max_ang
                cmd.linear.x = float(np.clip(1.0 - r / target, 0.0, 1.0)) * max_lin
            cv2.circle(frame, (int(x), int(y)), int(r), (0, 255, 0), 2)
        elif mode == 'follow':
            cmd.angular.z = 0.6                          # no ball: spin slowly and search
        self.pub.publish(cmd)

        if self.get_parameter('show').value:
            cv2.line(frame, (w // 2, 0), (w // 2, h), (255, 255, 0), 1)
            cv2.line(frame, (0, h // 2), (w, h // 2), (255, 255, 0), 1)
            cv2.putText(frame, f'v={cmd.linear.x:+.2f} m/s  w={cmd.angular.z:+.2f} rad/s',
                        (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cv2.imshow('ball_tracker', frame)
            cv2.imshow('mask', mask)
            cv2.waitKey(1)

    def shutdown(self):
        self.pub.publish(Twist())
        self.cap.release()
        cv2.destroyAllWindows()


def main():
    rclpy.init()
    node = BallTracker()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.shutdown()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
