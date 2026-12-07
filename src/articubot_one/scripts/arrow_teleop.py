#!/usr/bin/env python3
"""Arrow-key teleop for ROS 2.

Publishes geometry_msgs/Twist on /cmd_vel_joy (the highest-priority twist_mux input).

Keys:
    Up / Down      forward / backward
    Left / Right   turn left / right
    Space          stop
    + / -          increase / decrease speed
    q              quit

Run (after sourcing ROS 2 and the workspace):
    python3 arrow_teleop.py
"""

import select
import sys
import termios
import time
import tty

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node

HELP = """
Arrow-key teleop  (publishing on /cmd_vel_joy)
----------------------------------------------
   Up / Down     : forward / backward
   Left / Right  : turn left / right
   Space         : stop
   + / -         : speed up / slow down
   q             : quit
Hold an arrow key to keep moving; release to stop.
"""

KEYS = {
    '\x1b[A': (1.0, 0.0),    # Up
    '\x1b[B': (-1.0, 0.0),   # Down
    '\x1b[D': (0.0, 1.0),    # Left
    '\x1b[C': (0.0, -1.0),   # Right
}

RELEASE_TIMEOUT = 0.6   # s without a key event before stopping (covers keyboard repeat delay)
PUBLISH_PERIOD = 0.05   # s (20 Hz)


def read_key(timeout):
    """Return one key (arrow keys as their 3-char escape sequence), or '' on timeout."""
    ready, _, _ = select.select([sys.stdin], [], [], timeout)
    if not ready:
        return ''
    key = sys.stdin.read(1)
    if key == '\x1b':
        key += sys.stdin.read(2)
    return key


class ArrowTeleop(Node):
    def __init__(self):
        super().__init__('arrow_teleop')
        self.pub = self.create_publisher(Twist, 'cmd_vel_joy', 10)
        self.linear_speed = 0.3    # m/s
        self.angular_speed = 0.8   # rad/s

    def publish(self, lin, ang):
        msg = Twist()
        msg.linear.x = lin * self.linear_speed
        msg.angular.z = ang * self.angular_speed
        self.pub.publish(msg)


def main():
    settings = termios.tcgetattr(sys.stdin)
    rclpy.init()
    node = ArrowTeleop()
    print(HELP)
    print(f'speed: linear {node.linear_speed:.2f} m/s, angular {node.angular_speed:.2f} rad/s')

    lin, ang = 0.0, 0.0
    last_key_time = 0.0
    try:
        tty.setcbreak(sys.stdin.fileno())
        while rclpy.ok():
            key = read_key(PUBLISH_PERIOD)
            now = time.time()

            if key in KEYS:
                lin, ang = KEYS[key]
                last_key_time = now
            elif key == ' ':
                lin, ang = 0.0, 0.0
            elif key in ('+', '='):
                node.linear_speed *= 1.1
                node.angular_speed *= 1.1
                print(f'speed: linear {node.linear_speed:.2f} m/s, angular {node.angular_speed:.2f} rad/s')
            elif key in ('-', '_'):
                node.linear_speed *= 0.9
                node.angular_speed *= 0.9
                print(f'speed: linear {node.linear_speed:.2f} m/s, angular {node.angular_speed:.2f} rad/s')
            elif key == 'q':
                break

            if now - last_key_time > RELEASE_TIMEOUT:
                lin, ang = 0.0, 0.0

            node.publish(lin, ang)
            rclpy.spin_once(node, timeout_sec=0.0)
    finally:
        node.publish(0.0, 0.0)
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()