from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    lower_port = LaunchConfiguration('lower_serial_port')
    upper_port = LaunchConfiguration('upper_serial_port')
    serial_baud = LaunchConfiguration('serial_baud')
    timeout_ms = LaunchConfiguration('communication_timeout_ms')
    web_port = LaunchConfiguration('web_port')
    return LaunchDescription([
        DeclareLaunchArgument(
            'lower_serial_port',
            default_value='/dev/ttyUSB0',
            description='USB serial device for ESP32 1 / Lower Arm',
        ),
        DeclareLaunchArgument(
            'upper_serial_port',
            default_value='/dev/ttyUSB1',
            description='USB serial device for ESP32 2 / Upper Arm',
        ),
        DeclareLaunchArgument(
            'serial_baud',
            default_value='115200',
        ),
        DeclareLaunchArgument(
            'communication_timeout_ms',
            default_value='0',
            description='TBD; zero disables the communication timeout',
        ),
        DeclareLaunchArgument(
            'web_port',
            default_value='8088',
            description='Local Vajra web control port',
        ),
        Node(
            package='ros_bt',
            executable='espA_read_enc',
            name='espA_read_enc',
            parameters=[{
                'lower_serial_port': lower_port,
                'serial_baud': serial_baud,
                'communication_timeout_ms': timeout_ms,
            }],
        ),
        Node(
            package='ros_bt',
            executable='espB_read_enc',
            name='espB_read_enc',
            parameters=[{
                'upper_serial_port': upper_port,
                'serial_baud': serial_baud,
                'communication_timeout_ms': timeout_ms,
            }],
        ),
        Node(
            package='ros_bt',
            executable='ros_write_motors_espA',
            name='motors_espA',
        ),
        Node(
            package='ros_bt',
            executable='ros_write_motors_espB',
            name='motors_espB',
            parameters=[{'motor_output_limit': 255}],
        ),
        Node(
            package='ros_bt',
            executable='esp_read_enc_merger',
            name='enc_merger',
        ),
        Node(
            package='controls',
            executable='control_node_v2',
            name='control_node_v2',
        ),
        Node(
            package='test_pubsub',
            executable='web_control',
            name='web_control',
            parameters=[{'web_port': web_port}],
        ),
    ])
