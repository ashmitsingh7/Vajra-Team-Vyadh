from ros_bt.serial_protocol import (
    build_motor_frame,
    build_stop,
    LOWER_ID,
    parse_identity,
    timeout_expired,
    validate_telemetry,
)


class Motor:
    def __init__(self, direction, pwm):
        self.direction = direction
        self.pwm = pwm


def test_motor_frame_contains_expected_board_and_count():
    frame = build_motor_frame(
        LOWER_ID,
        7,
        [Motor(True, 255), Motor(False, 100), Motor(True, 0)],
    )
    payload = frame.decode('ascii')
    assert payload.startswith('M,VAJRA_LOWER,7,3,')
    assert payload.endswith('\n')


def test_stop_frame_is_explicit():
    payload = build_stop(LOWER_ID, 9).decode('ascii')
    assert payload.startswith('S,VAJRA_LOWER,9,')


def test_identity_parser_accepts_only_expected_shape():
    assert parse_identity(
        """{"type":"identity","id":"VAJRA_LOWER","protocol":1}"""
    ) == LOWER_ID
    assert parse_identity(
        """{"type":"identity","id":"WRONG_BOARD","protocol":1}"""
    ) is None


def test_invalid_telemetry_is_rejected():
    assert validate_telemetry(
        """{"type":"telemetry","id":"WRONG","values":[1,2,3]}""",
        LOWER_ID,
        3,
    ) is None


def test_zero_timeout_does_not_stop():
    assert timeout_expired(100, 100000, 0) is False


def test_timeout_requires_last_command_and_threshold():
    assert timeout_expired(None, 100000, 100) is False
    assert timeout_expired(100, 200, 100) is False
    assert timeout_expired(100, 202, 100) is True
    assert validate_telemetry(
        """{"type":"telemetry","id":"VAJRA_LOWER","values":[1,2]}""",
        LOWER_ID,
        3,
    ) is None
