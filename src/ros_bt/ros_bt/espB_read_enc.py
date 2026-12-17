from custom_msg.msg import BoardMotorCommands
import rclpy
from rclpy.node import Node
from ros_bt.serial_protocol import (
    build_identity_request,
    build_motor_frame,
    build_stop,
    parse_identity,
    timeout_expired,
    UPPER_ID,
    validate_telemetry,
)
import serial
from std_msgs.msg import Bool, Float32MultiArray


class BTReaderESP_B(Node):
    def __init__(self):
        super().__init__('bt_reader_espB')
        self.declare_parameter('upper_serial_port', '/dev/ttyUSB1')
        self.declare_parameter('serial_baud', 115200)
        self.declare_parameter('communication_timeout_ms', 0)

        self.port = self.get_parameter('upper_serial_port').value
        self.baud = int(self.get_parameter('serial_baud').value)
        self.timeout_ms = int(self.get_parameter(
            'communication_timeout_ms').value)
        self.serial = None
        self.identified = False
        self.sequence = 0
        self.buffer = b''
        self.latest_command = None
        self.last_valid_command_ms = None
        self.timeout_latched = False

        self.pub = self.create_publisher(
            Float32MultiArray, 'esp2_angles', 10
        )
        self.status_pub = self.create_publisher(
            Bool, 'esp2_link_status', 10
        )
        self.create_subscription(
            BoardMotorCommands,
            'esp2_motor_commands',
            self.command_callback,
            10,
        )
        self.create_timer(0.02, self.poll)
        self.create_timer(0.02, self.repeat_command)
        self.create_timer(1.0, self.ensure_connection)

    def ensure_connection(self):
        if self.serial is not None:
            return
        try:
            self.serial = serial.Serial(
                self.port,
                baudrate=self.baud,
                timeout=0.05,
                write_timeout=0.1,
            )
            self.identified = False
            self.timeout_latched = False
            self.latest_command = None
            self.last_valid_command_ms = None
            self.serial.write(build_identity_request())
            self.get_logger().info(
                f'Opened upper-arm serial port {self.port}'
            )
        except (serial.SerialException, OSError) as exc:
            self.serial = None
            self.identified = False
            self.get_logger().warn(
                f'Upper-arm serial unavailable on {self.port}: {exc}'
            )
            self.status_pub.publish(Bool(data=False))

    def command_callback(self, command):
        self.latest_command = command
        self.timeout_latched = False
        self.last_valid_command_ms = (
            self.get_clock().now().nanoseconds // 1000000
        )
        if self.identified:
            motors = [command.m1, command.m2, command.m3, command.m4]
            self.write_frame(build_motor_frame(
                UPPER_ID, self.sequence, motors))
            self.sequence = (self.sequence + 1) & 0xffff

    def repeat_command(self):
        if not self.identified:
            return
        if self.timeout_ms > 0:
            now_ms = self.get_clock().now().nanoseconds // 1000000
            if timeout_expired(
                    self.last_valid_command_ms,
                    now_ms,
                    self.timeout_ms):
                if not self.timeout_latched:
                    self.write_frame(build_stop(UPPER_ID, self.sequence))
                    self.sequence = (self.sequence + 1) & 0xffff
                    self.timeout_latched = True
                return
        if self.latest_command is not None:
            motors = [
                self.latest_command.m1,
                self.latest_command.m2,
                self.latest_command.m3,
                self.latest_command.m4,
            ]
            self.write_frame(build_motor_frame(
                UPPER_ID, self.sequence, motors))
            self.sequence = (self.sequence + 1) & 0xffff

    def write_frame(self, frame):
        if self.serial is None:
            return
        try:
            self.serial.write(frame)
        except (serial.SerialException, OSError) as exc:
            self.get_logger().error(
                f'Upper-arm serial write failed: {exc}'
            )
            try:
                self.serial.close()
            except Exception:
                pass
            self.serial = None
            self.identified = False
            self.status_pub.publish(Bool(data=False))

    def poll(self):
        if self.serial is None:
            self.ensure_connection()
            return
        try:
            data = self.serial.read(1024)
            if not data:
                return
            self.buffer += data
            while b'\n' in self.buffer:
                line, self.buffer = self.buffer.split(b'\n', 1)
                line = line.decode('utf-8', errors='ignore').strip()
                if not line:
                    continue
                if not self.identified:
                    board_id = parse_identity(line)
                    if board_id == UPPER_ID:
                        self.identified = True
                        self.sequence = 0
                        self.timeout_latched = False
                        self.last_valid_command_ms = (
                            self.get_clock().now().nanoseconds // 1000000
                        )
                        self.write_frame(build_stop(UPPER_ID, self.sequence))
                        self.sequence = (self.sequence + 1) & 0xffff
                        self.status_pub.publish(Bool(data=True))
                        self.get_logger().info(
                            'Verified VAJRA_UPPER identity'
                        )
                    elif board_id is not None:
                        self.get_logger().error(
                            f'Wrong board identity on upper port: {board_id}'
                        )
                    continue
                values = validate_telemetry(line, UPPER_ID, 4)
                if values is None:
                    self.get_logger().warn(
                        'Rejected invalid upper-arm telemetry'
                    )
                    continue
                msg = Float32MultiArray()
                msg.data = values
                self.pub.publish(msg)
        except (serial.SerialException, OSError) as exc:
            self.get_logger().error(
                f'Upper-arm serial read failed: {exc}'
            )
            try:
                self.serial.close()
            except Exception:
                pass
            self.serial = None
            self.identified = False
            self.status_pub.publish(Bool(data=False))


def main():
    rclpy.init()
    rclpy.spin(BTReaderESP_B())
    rclpy.shutdown()
