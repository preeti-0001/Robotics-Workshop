"""Side quest - give ROSBot a voice through a rescued Bluetooth speaker.

Plays sound on the laptop's current audio output, so pair the speaker first.
Beeps faster as /distance (from the ESP32) gets smaller, and speaks any text
sent to /say. Nothing changes in the robot's firmware.

    ros2 run workshop_bot voice --ros-args -p far:=80.0
    ros2 topic pub --once /say std_msgs/msg/String "{data: 'Hello, I am ROSBot'}"
"""
import math
import os
import shutil
import struct
import subprocess
import tempfile
import wave

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, String

NEAR_CM = 15.0      # the firmware refuses to drive forward closer than this


def write_beep(path, hz=1000, seconds=0.12, volume=0.4, rate=44100):
    """Save one sine beep as a WAV file, with 5 ms fades so it doesn't click."""
    total, fade = int(rate * seconds), int(rate * 0.005)
    frames = bytearray()
    for n in range(total):
        edge = min(1.0, n / fade, (total - n) / fade)
        frames += struct.pack('<h', int(32767 * volume * edge * math.sin(2 * math.pi * hz * n / rate)))
    with wave.open(path, 'wb') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(bytes(frames))


def beep_period(distance, far):
    """Seconds between beeps, or None for silence. -1 means "no echo"."""
    if distance is None or distance < 0 or distance > far:
        return None
    closeness = (distance - NEAR_CM) / max(far - NEAR_CM, 1.0)
    return 0.25 + 0.95 * min(1.0, max(0.0, closeness))


def first_installed(*programs):
    return next((p for p in programs if shutil.which(p)), None)


class Voice(Node):
    def __init__(self):
        super().__init__('voice')
        self.declare_parameter('far', 80.0)            # cm, silent beyond this
        self.player = first_installed('paplay', 'pw-play', 'aplay')
        self.speaker = first_installed('spd-say', 'espeak-ng', 'espeak')
        if self.player is None:
            self.get_logger().error('No audio player found: sudo apt install alsa-utils')
        if self.speaker is None:
            self.get_logger().warn('No speech program found: sudo apt install espeak-ng')

        self.beep_file = os.path.join(tempfile.mkdtemp(prefix='rosbot_voice_'), 'beep.wav')
        write_beep(self.beep_file)

        self.distance = None
        self.last_reading = 0.0
        self.last_beep = 0.0
        self.sound = None                              # the beep that is playing now
        self.speech = None
        self.create_subscription(Float32, 'distance', self.on_distance, 10)
        self.create_subscription(String, 'say', self.on_say, 10)
        self.create_timer(0.05, self.step)
        self.get_logger().info('Voice ready - listening to /distance and /say')

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def on_distance(self, msg):
        self.distance = msg.data
        self.last_reading = self.now()

    def on_say(self, msg):
        if self.speaker is None or not msg.data.strip():
            return
        if self.speech and self.speech.poll() is None:
            self.get_logger().warn('Still talking - skipped a message')
            return
        # "--" stops text that starts with a dash from being read as an option
        self.speech = subprocess.Popen([self.speaker, '--', msg.data])

    def step(self):
        now = self.now()
        if self.player is None or now - self.last_reading > 1.0:
            return                                     # robot is silent: so are we
        period = beep_period(self.distance, self.get_parameter('far').value)
        if period is None or now - self.last_beep < period:
            return
        if self.sound and self.sound.poll() is None:
            return                                     # previous beep still playing
        self.sound = subprocess.Popen([self.player, self.beep_file])
        self.last_beep = now


def main():
    rclpy.init()
    node = Voice()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        shutil.rmtree(os.path.dirname(node.beep_file), ignore_errors=True)
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
