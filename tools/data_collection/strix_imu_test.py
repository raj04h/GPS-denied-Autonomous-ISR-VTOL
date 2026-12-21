from pymavlink import mavutil
import time

port = (
    "/dev/serial/by-id/"
    "usb-ArduPilot_Zerodrag_Strix_R0.1_"
    "310032001551343131393036-if00"
)

print("Connecting to Strix...")
m = mavutil.mavlink_connection(
    port, baud=115200, source_system=255
)

try:
    hb = m.wait_heartbeat(timeout=10)
    if hb is None:
        print("FAIL: No heartbeat received")
        raise SystemExit(1)

    print(
        f"Heartbeat OK: system={m.target_system}, "
        f"component={m.target_component}"
    )

    m.mav.command_long_send(
        m.target_system,
        m.target_component,
        mavutil.mavlink.MAV_CMD_SET_MESSAGE_INTERVAL,
        0,
        27, 20000, 0, 0, 0, 0, 0
    )

    start = time.monotonic()
    count = 0
    samples = []

    while time.monotonic() - start < 5:
        msg = m.recv_match(
            type="RAW_IMU", blocking=True, timeout=0.5
        )
        if msg is not None:
            count += 1
            if len(samples) < 3:
                samples.append(msg)

    print(f"RAW_IMU messages in 5 seconds: {count}")
    print(f"Approximate rate: {count / 5:.1f} Hz")

    for sample in samples:
        print(sample)

finally:
    m.close()
