import json
import zlib


LOWER_ID = 'VAJRA_LOWER'
UPPER_ID = 'VAJRA_UPPER'


def _checksum(text):
    return zlib.crc32(text.encode('ascii')) & 0xffffffff


def build_identity_request():
    return b'IDENTIFY\n'


def build_stop(board_id, sequence):
    payload = f'S,{board_id},{sequence}'
    return f'{payload},{_checksum(payload)}\n'.encode('ascii')


def build_motor_frame(board_id, sequence, motors):
    pairs = []
    for motor in motors:
        pairs.extend([
            str(1 if motor.direction else 0),
            str(int(motor.pwm) & 0xff),
        ])
    payload = f'M,{board_id},{sequence},{len(motors)},' + ','.join(pairs)
    return f'{payload},{_checksum(payload)}\n'.encode('ascii')


def parse_identity(line):
    try:
        obj = decode_json(line)
    except ValueError:
        return None
    if not isinstance(obj, dict):
        return None
    if obj.get('type') != 'identity':
        return None
    board_id = obj.get('id')
    if board_id not in (LOWER_ID, UPPER_ID):
        return None
    return board_id


def decode_json(line):
    return json.loads(line)


def validate_telemetry(line, expected_id, expected_values):
    try:
        obj = decode_json(line)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict):
        return None
    if obj.get('id') != expected_id:
        return None
    if obj.get('type') != 'telemetry':
        return None
    values = obj.get('values')
    if not isinstance(values, list) or len(values) != expected_values:
        return None
    try:
        return [float(value) for value in values]
    except (TypeError, ValueError):
        return None


def timeout_expired(last_command_ms, now_ms, timeout_ms):
    if timeout_ms <= 0 or last_command_ms is None:
        return False
    return now_ms - last_command_ms > timeout_ms
