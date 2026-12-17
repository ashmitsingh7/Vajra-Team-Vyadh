from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from urllib.parse import parse_qs

from ament_index_python.packages import get_package_share_directory
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class WebControlNode(Node):
    def __init__(self):
        super().__init__('vajra_web_control')
        self.declare_parameter('web_port', 8088)
        self.port = int(self.get_parameter('web_port').value)
        self.publisher = self.create_publisher(String, '/user_input', 10)
        share = get_package_share_directory('test_pubsub')
        self.html_path = share + '/web/control.html'
        self.server = None
        self.thread = None
        self.create_timer(0.01, self.start_server)

    def start_server(self):
        node = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(handler):
                if handler.path == '/':
                    try:
                        with open(node.html_path, 'rb') as html:
                            body = html.read()
                        handler.send_response(200)
                        handler.send_header('Content-Type', 'text/html')
                        handler.send_header('Cache-Control', 'no-store')
                        handler.end_headers()
                        handler.wfile.write(body)
                    except OSError:
                        handler.send_error(404)
                else:
                    handler.send_error(404)

            def do_POST(handler):
                if handler.path != '/command':
                    handler.send_error(404)
                    return
                length = int(handler.headers.get('Content-Length', '0'))
                body = handler.rfile.read(length).decode('utf-8')
                data = parse_qs(body)
                command = data.get('command', [''])[0].strip()
                if not command:
                    handler.send_error(400)
                    return
                msg = String()
                msg.data = command
                node.publisher.publish(msg)
                response = json.dumps({'ok': True, 'command': command})
                handler.send_response(200)
                handler.send_header('Content-Type', 'application/json')
                handler.end_headers()
                handler.wfile.write(response.encode('utf-8'))

            def log_message(handler, format_string, *args):
                return

        if self.server is None:
            self.server = ThreadingHTTPServer(
                ('127.0.0.1', self.port), Handler)
            self.thread = threading.Thread(
                target=self.server.serve_forever, daemon=True)
            self.thread.start()
            self.get_logger().info(
                f'Vajra web control listening on http://127.0.0.1:{self.port}'
            )

    def destroy_node(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = WebControlNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
