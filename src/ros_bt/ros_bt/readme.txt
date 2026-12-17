Vajra ROS serial nodes

espA_read_enc and espB_read_enc own the two USB serial ports.
They verify board identity, validate telemetry, and send checked motor/STOP
frames. The lower and upper motor router nodes publish board-local motor
commands. esp_read_enc_merger preserves the existing encoder_angles topic:
lower values are turntable, shoulder, elbow; upper values are wrist pitch,
differential A, differential B, and ACS712 raw ADC.
