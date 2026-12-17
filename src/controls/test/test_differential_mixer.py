from controls.differential_mixer import mix_wrist


def test_pure_yaw():
    assert mix_wrist(100, 0) == (100, 100)


def test_pure_roll():
    assert mix_wrist(0, 100) == (100, -100)


def test_common_scaling():
    motor_a, motor_b = mix_wrist(200, 200)
    assert motor_a == 255
    assert motor_b == 0
    assert abs(motor_a) <= 255
    assert abs(motor_b) <= 255


def test_independent_inversions():
    assert mix_wrist(100, 100, invert_motor_a=True,
                     invert_motor_b=True) == (-200, 0)
