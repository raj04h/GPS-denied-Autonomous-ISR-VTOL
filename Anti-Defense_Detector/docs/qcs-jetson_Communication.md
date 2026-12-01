import pypandoc, os, textwrap
content = r"""# QGroundControl–Jetson–ArduPilot Connection

## 1. Purpose

This document records the working network arrangement and the troubleshooting steps used to establish MAVLink communication between QGroundControl (QGC) on the ROS PC and the ArduPilot flight controller connected to the Jetson Orin Nano.

**Result:** QGroundControl successfully connected and displayed vehicle telemetry and position. The screenshot showed ArduPilot in Guided mode. The vehicle was **not armed**; pre-arm warnings remained.

## 2. System architecture

| Component | Host | Address / interface | Role |
|---|---|---|---|
| QGroundControl | ROS PC / laptop (`ros-pc`) | `192.168.55.100`, interface `enx9a82a56e3ec8` | Ground Control Station; listens on UDP `14550` |
| MAVROS + MAVROS Router | Jetson Orin Nano (`ubuntu`) | `192.168.55.1`, interface `l4tbr0` | Connects to FCU and routes MAVLink to QGC |
| ArduPilot FCU | Connected to Jetson over USB serial | `/dev/serial/by-id/usb-ArduPilot_Zerodrag_Strix_R0.1_310032001551343131393036-if00` at `115200` baud | Flight controller |

ROS 2 applications and MAVROS run on the Jetson. QGroundControl runs on the ROS PC only.

### MAVLink data path

```text
ArduPilot FCU
    |
    | USB serial, 115200 baud
    v
Jetson Orin Nano (192.168.55.1)
    |
    | MAVROS / MAVROS Router
    | UDP source/bind port: 14555
    | UDP destination: 192.168.55.100:14550
    v
ROS PC / Laptop (192.168.55.100)
    |
    | QGroundControl listening on UDP 14550
    v
Vehicle telemetry and status in QGC
```

The Jetson and ROS PC were on the same `192.168.55.0/24` link. Bidirectional ping had been verified.

## 3. Critical UDP endpoint configuration

The final working endpoint configuration is:

```text
udp://0.0.0.0:14555@192.168.55.100:14550
```

Interpretation:

- `0.0.0.0:14555` — MAVROS Router binds/listens on UDP port `14555` on the Jetson.
- `192.168.55.100:14550` — MAVLink packets are sent to QGroundControl on the ROS PC.

**Important:** `127.0.0.1` always means the local machine where the process is running. Since MAVROS Router runs on the Jetson, `127.0.0.1:14550` points back to the Jetson, not to QGC on the laptop. The earlier endpoint using loopback was incorrect.

## 4. QGroundControl configuration (ROS PC)

1. Start QGroundControl on the ROS PC.
2. Open **Application Settings → Comm Links**.
3. Create or select the UDP link:
   - Name: `Jetson_MAVLink`
   - Type: `UDP`
   - Listening port: `14550`
4. Connect the link.

The QGC process was observed listening on UDP `0.0.0.0:14550` (PID `152783`). Do not change the QGC listening port when using the endpoint above.

## 5. MAVROS Router endpoint commands (Jetson)

Run these commands on the **Jetson**, where `/uas1/mavros_router` is running.

### 5.1 Remove the earlier incorrect loopback endpoint

The incorrect endpoint was endpoint ID `1008`:

```bash
ros2 service call /uas1/mavros_router/del_endpoint mavros_msgs/srv/EndpointDel "{id: 1008, url: 'udp://0.0.0.0:14555@127.0.0.1:14550', type: 1}"
```

This ID refers to the endpoint observed during this troubleshooting session. If reproducing the setup later, first inspect diagnostics and use the actual current ID and URL rather than assuming the ID remains `1008`.

### 5.2 Add the correct GCS endpoint

```bash
ros2 service call /uas1/mavros_router/add_endpoint mavros_msgs/srv/EndpointAdd "{url: 'udp://0.0.0.0:14555@192.168.55.100:14550', type: 1}"
```

`type: 1` is `TYPE_GCS`.

The service response returns a newly assigned endpoint ID. Record that ID in the deployment log. Endpoint IDs are runtime-assigned and should not be assumed to remain the same after a restart.

## 6. Verification commands

### 6.1 Verify Jetson ↔ ROS PC network reachability

Run from the Jetson:

```bash
ping -c 4 192.168.55.100
```

Run from the ROS PC:

```bash
ping -c 4 192.168.55.1
```

Both directions were previously verified successfully.

### 6.2 Verify MAVROS Router endpoint status (Jetson)

```bash
timeout 8 ros2 topic echo /diagnostics | grep -A 25 -B 2 "mavros_router"
```

Check that the GCS endpoint URL contains:

```text
udp://0.0.0.0:14555@192.168.55.100:14550
```

Expected healthy indicators include `message: ok`, no increasing dropped packets, and non-zero transmitted bytes when MAVLink traffic is being routed.

### 6.3 Verify MAVROS state (Jetson)

```bash
ros2 topic echo /uas1/mavros/state --once
```

The earlier FCU connection state reported `connected: true`. The vehicle was in `STABILIZE` at that earlier check; QGC later displayed `Guided`.

### 6.4 Verify QGC UDP listener (ROS PC)

```bash
sudo ss -uapne | grep -E '14550|14555'
```

On the ROS PC, QGC should appear listening on UDP `14550`. The Jetson's router socket is remote, so it should **not** be expected to appear in the ROS PC's local `ss` output.

### 6.5 Optional packet capture (ROS PC)

To inspect packets arriving from the Jetson, capture on the ROS PC's Jetson-facing network interface, not loopback:

```bash
sudo tcpdump -ni enx9a82a56e3ec8 'udp port 14550 or udp port 14555'
```

The earlier `tcpdump -ni lo ...` test captured zero packets because `lo` is the laptop's loopback interface; it does not carry packets arriving from the Jetson over the network.

## 7. Troubleshooting findings

| Observation | Explanation / action |
|---|---|
| QGC listens on `14550` | Correct for this setup; retain this port. |
| Router endpoint used `127.0.0.1:14550` | Incorrect because the router runs on Jetson. Replace with laptop address `192.168.55.100:14550`. |
| Laptop `ss` showed QGC on `14550` but no `14555` | Expected after recognizing the router is on Jetson; inspect the router socket on Jetson if needed. |
| Laptop `tcpdump` on `lo` captured zero packets | Wrong interface for Jetson-to-laptop traffic. Capture on `enx9a82a56e3ec8` or `any`. |
| Router diagnostics showed TX bytes but no RX bytes on the GCS endpoint | Router was transmitting toward the configured destination but had not received return traffic. Check destination IP and QGC listener. |
| An earlier endpoint `1003` used `udp://192.168.55.1:14550` and was deleted | This was a stale/incorrect endpoint removed during troubleshooting. Do not recreate it. |

## 8. Connection result and remaining vehicle warnings

QGroundControl ultimately displayed the connected ArduPilot vehicle, telemetry, map position, and `Guided` mode.

The following vehicle warnings were still visible:

- `Arm: RC not found`
- `PreArm: Battery 1 low voltage failsafe`

These are **vehicle pre-arm/configuration warnings**, not evidence of a failed MAVLink network connection. The vehicle remained unarmed. Resolve and verify these warnings independently before any arming attempt. Keep propellers removed during bench checks.

## 9. Final configuration summary

| Setting | Value |
|---|---|
| QGC host | ROS PC / laptop |
| QGC UDP listening port | `14550` |
| MAVROS Router host | Jetson Orin Nano |
| Router UDP bind port | `14555` |
| Router GCS destination | `192.168.55.100:14550` |
| Router endpoint URL | `udp://0.0.0.0:14555@192.168.55.100:14550` |
| Router endpoint type | `1` (`TYPE_GCS`) |
| FCU serial baud rate | `115200` |

**Operational rule:** If the ROS PC or Jetson IP changes, update the router endpoint destination accordingly. Do not use `127.0.0.1` for a remote QGC host.
"""
out = "/mnt/data/connection.md"
pypandoc.convert_text(content, "md", format="md", outputfile=out, extra_args=["--standalone"])
print(out, os.path.getsize(out))
