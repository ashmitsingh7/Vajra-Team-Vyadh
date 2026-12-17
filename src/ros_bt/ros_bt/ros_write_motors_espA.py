from custom_msg.msg import BoardMotorCommands, Joints
import rclpy
from rclpy.node import Node


class MotorBTTxEspA(Node):
    def __init__(self):
        super().__init__('motor_bt_tx_espA')
        self.sub = self.create_subscription(
            Joints,
            'motor_commands',
            self.cb,
            10
        )
        self.pub = self.create_publisher(
            BoardMotorCommands, 'esp1_motor_commands', 10
        )
        self.get_logger().info(
            'Lower-arm motor router started; USB serial is owned by espA_read_enc'
        )

    def cb(self, msg: Joints):
        command = BoardMotorCommands()
        command.m1 = msg.turntable
        command.m2 = msg.shoulder
        command.m3 = msg.elbow
        command.m4 = self._rest()
        self.pub.publish(command)

    def _rest(self):
        from custom_msg.msg import MotorControl
        motor = MotorControl()
        motor.direction = False
        motor.pwm = 0
        return motor


def main(args=None):
    rclpy.init(args=args)
    node = MotorBTTxEspA()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
