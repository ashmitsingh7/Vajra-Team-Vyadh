def mix_wrist(yaw, roll, output_limit=255,
              invert_motor_a=False, invert_motor_b=False):
    """
    Return (motor_a, motor_b) signed commands.

    Positive yaw rotates both motors in the same direction.
    Positive roll rotates motor A positive and motor B negative.
    """
    yaw = max(-255, min(255, int(yaw)))
    roll = max(-255, min(255, int(roll)))
    motor_a = yaw + roll
    motor_b = yaw - roll
    scale_limit = max(abs(motor_a), abs(motor_b))
    if scale_limit > output_limit and scale_limit > 0:
        scale = float(output_limit) / float(scale_limit)
        motor_a = int(round(motor_a * scale))
        motor_b = int(round(motor_b * scale))

    if invert_motor_a:
        motor_a = -motor_a
    if invert_motor_b:
        motor_b = -motor_b
    return motor_a, motor_b
