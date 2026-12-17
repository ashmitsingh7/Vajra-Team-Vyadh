from custom_msg.msg import Joints, MotorControl
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class JointControlNode(Node):
    def __init__(self):
        super().__init__('joint_control_node_v2')
        self.get_logger().info('Joint Control Node v2 started')
        self.motor_pub = self.create_publisher(
            Joints, 'motor_commands', 10
        )
        self.input_sub = self.create_subscription(
            String, 'user_input', self.input_callback, 10
        )
        self.GRIPPER_MAP = {
            'r': [('gripper', +1)],  # open
            'f': [('gripper', -1)],  # close
        }
        self.WRIST_PITCH_MAP = {
            't': [('wrist_pitch', +1)],
            'g': [('wrist_pitch', -1)],
        }
        self.WRIST_YAW_MAP = {
            'y': [('wrist_yaw', +1)],
            'h': [('wrist_yaw', -1)],
        }
        self.WRIST_ROLL_MAP = {
            'u': [('wrist_roll', +1)],
            'j': [('wrist_roll', -1)],
        }
        self.SHOULDER_MAP = {
            'i': [('shoulder', +1)],
            'k': [('shoulder', -1)],
        }
        self.ELBOW_MAP = {
            'o': [('elbow', +1)],  # flex
            'l': [('elbow', -1)],  # extend
        }
        self.TURNTABLE_MAP = {
            'q': [('turntable', +1)],
            'e': [('turntable', -1)],
        }
        self.STOP_KEY = 'x'
        self.PWM = 255
        self.latest = Joints()
        self._clear(self.latest)
        self.create_timer(0.02, self.publish_latest)

    def _clear(self, joints):
        joints.turntable = self._rest()
        joints.shoulder = self._rest()
        joints.elbow = self._rest()
        joints.wrist_pitch = self._rest()
        joints.wrist_yaw = self._rest()
        joints.wrist_roll = self._rest()
        joints.gripper = self._rest()

    def input_callback(self, msg: String):
        key = msg.data.strip().lower()
        joints = Joints()
        self._clear(joints)

        if key == self.STOP_KEY:
            self.latest = joints
            self.get_logger().warn('STOP ALL MOTORS')
            return
        if '=' in key:
            for item in key.split(','):
                if '=' not in item:
                    continue
                name, value = item.split('=', 1)
                name = name.strip()
                try:
                    signed_value = int(value.strip())
                except ValueError:
                    continue
                field = {
                    'turntable': 'turntable',
                    'shoulder': 'shoulder',
                    'elbow': 'elbow',
                    'pitch': 'wrist_pitch',
                    'wrist_pitch': 'wrist_pitch',
                    'yaw': 'wrist_yaw',
                    'wrist_yaw': 'wrist_yaw',
                    'roll': 'wrist_roll',
                    'wrist_roll': 'wrist_roll',
                    'gripper': 'gripper',
                }.get(name)
                if field is not None:
                    setattr(joints, field, self._signed_motor(signed_value))
            if any(getattr(joints, name).pwm != 0 for name in (
                    'turntable', 'shoulder', 'elbow', 'wrist_pitch',
                    'wrist_yaw', 'wrist_roll', 'gripper')):
                self.latest = joints
                self.motor_pub.publish(joints)
                self.get_logger().info(f'Signed-axis command: {key}')
            else:
                self.latest = joints
                self.get_logger().warn(f'Stopped or empty axes: {key}')
            return
        for mapping in (
            self.GRIPPER_MAP,
            self.WRIST_PITCH_MAP,
            self.WRIST_YAW_MAP,
            self.WRIST_ROLL_MAP,
            self.SHOULDER_MAP,
            self.ELBOW_MAP,
            self.TURNTABLE_MAP,
        ):
            if key in mapping:
                self._apply_motion(joints, mapping[key])
                self.latest = joints
                self.motor_pub.publish(joints)
                return
        self.get_logger().warn(f'Unknown key: {key}')
        self.latest = joints

    def publish_latest(self):
        self.motor_pub.publish(self.latest)

    def _apply_motion(self, joints, motion_list):
        for joint_name, direction in motion_list:
            setattr(joints, joint_name, self._active(direction))

    def _rest(self):
        m = MotorControl()
        m.direction = False
        m.pwm = 0
        return m

    def _active(self, direction):
        m = MotorControl()
        m.direction = True if direction > 0 else False
        m.pwm = self.PWM
        return m

    def _signed_motor(self, value):
        m = MotorControl()
        m.direction = value >= 0
        m.pwm = max(0, min(255, abs(value)))
        return m


def main():
    rclpy.init()
    node = JointControlNode()
    try:
        rclpy.spin(node)
    finally:
        node.latest = Joints()
        node._clear(node.latest)
        node.motor_pub.publish(node.latest)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
