from controls.differential_mixer import mix_wrist
from custom_msg.msg import BoardMotorCommands, Joints, MotorControl
import rclpy
from rclpy.node import Node


class MotorBTTxEspB(Node):
    def __init__(self):
        super().__init__('motor_bt_tx_espB')
        self.sub = self.create_subscription(
            Joints,
            'motor_commands',
            self.cb,
            10
        )
        self.pub = self.create_publisher(
            BoardMotorCommands, 'esp2_motor_commands', 10
        )
        self.declare_parameter('motor_output_limit', 255)
        self.get_logger().info(
            'Upper-arm motor router started; USB serial is owned by espB_read_enc'
        )

    def cb(self, msg: Joints):
        limit = int(self.get_parameter(
            'motor_output_limit').value)
        limit = max(1, min(255, limit))

        yaw = self._signed(msg.wrist_yaw)
        roll = self._signed(msg.wrist_roll)
        motor_a, motor_b = mix_wrist(yaw, roll, limit)

        command = BoardMotorCommands()
        command.m1 = self._motor_from_signed(self._signed(msg.wrist_pitch))
        command.m2 = self._motor_from_signed(motor_a)
        command.m3 = self._motor_from_signed(motor_b)
        command.m4 = msg.gripper
        self.pub.publish(command)

    def _signed(self, motor):
        value = int(motor.pwm)
        return value if motor.direction else -value

    def _motor_from_signed(self, value):
        motor = MotorControl()
        motor.direction = value >= 0
        motor.pwm = abs(value) & 0xff
        return motor


def main(args=None):
    rclpy.init(args=args)
    node = MotorBTTxEspB()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
