# ROS 2–Linux–QGroundControl–Jetson Integration

**Project:** Autonomous ISR UAV platform  
**Document scope:** Linux and ROS 2 foundation on Jetson, plus QGroundControl (QGC) connectivity through MAVROS / MAVROS Router to an ArduPilot flight controller  
**Consolidated work packages:** P0.1 — ROS 2–Linux Connection; P0.2 — QGroundControl–Jetson–ArduPilot Connection  
**Status:** Consolidated setup and verification record

---

## 1. Purpose

This document consolidates the two foundational software and communication work packages:

- **P0.1 — ROS 2–Linux Connection:** establish ROS 2 Humble on the Jetson Linux environment, verify middleware and node communication, configure the ROS environment, and create the project workspace.
- **P0.2 — QGroundControl–Jetson–ArduPilot Connection:** establish the network path from QGroundControl on the ROS PC to the ArduPilot flight controller connected to the Jetson over USB serial, using MAVROS / MAVROS Router and UDP.

The document records the observed configurations, setup commands, verification procedures, troubleshooting findings, and remaining limitations.

**Connection result:** QGroundControl successfully connected and displayed vehicle telemetry and position. The screenshot showed ArduPilot in Guided mode. The vehicle was not armed; pre-arm warnings remained.

**Safety / verification boundary:** The records establish software, middleware, network, and MAVLink connectivity. They do not establish flight readiness or validate arming, actuator operation, autonomous guidance, or flight performance.

## 2. Consolidated System Architecture

```text
                         ROS PC / Laptop
                    Ubuntu development machine
                     QGroundControl (QGC)
                     ROS 2 remote terminal
                              │
                USB Ethernet / Jetson network
                  192.168.55.100/24
                  UDP listener: 14550
                              │
                              ▼
                    Jetson Linux Platform
                   192.168.55.1/24
                    ROS 2 Humble
                    RMW Fast DDS
                    MAVROS / MAVROS Router
                              │
                 USB CDC ACM / MAVLink 2
                    115200 baud (recorded)
                              │
                              ▼
                   ArduPilot Flight Controller
                   ZeroDrag Strix R0.1
```

The Jetson hosts ROS 2 applications, MAVROS and MAVROS Router. QGroundControl runs on the ROS PC. The flight controller connects to the Jetson through USB serial.

### 2.1 Recorded host and interface configuration

| Component | Host | Address / interface | Role |
|---|---|---|---|
| QGroundControl | ROS PC / laptop (`ros-pc`) | `192.168.55.100`, `enx9a82a56e3ec8` | Ground Control Station; UDP listener on `14550` |
| Jetson ROS 2 / MAVROS | Jetson (`ubuntu`) | `192.168.55.1`, `l4tbr0` | ROS 2 runtime, FCU interface and MAVLink routing |
| ArduPilot FCU | Connected to Jetson over USB serial | Persistent `/dev/serial/by-id/...-if00` path, `115200` baud | Flight controller |

**Platform naming note:** P0.1 describes the target as Jetson Orin NX 16GB. The P0.2 connection record describes it as Jetson Orin Nano. This document preserves the source-record discrepancy; confirm the physical compute module and update the hardware inventory before treating either label as authoritative.

## 3. P0.1 — ROS 2–Linux Connection

### 3.1 Objective

Establish and validate the ROS 2 Humble robotics middleware and development environment on the Jetson Linux platform.

The recorded objectives were to:

- Install ROS 2 Humble.
- Verify the ROS 2 middleware.
- Establish persistent ROS environment configuration.
- Create the project workspace.
- Validate basic ROS 2 publisher/subscriber communication.

### 3.2 P0.1 dataflow

```text
Ubuntu Laptop
     │
     │ USB Ethernet + SSH
     ▼
Jetson Linux
     │
     ▼
Ubuntu 22.04.5 LTS
     │
     ▼
ROS 2 Humble
     │
     ├── ROS 2 Nodes
     ├── RMW Fast DDS
     └── ROS 2 Topics
             │
             ▼
       Publisher → Subscriber
             │
             ▼
          /chatter
```

The Jetson provides the ROS 2 runtime. The laptop is used as the remote development and control interface.

### 3.3 Recorded target platform

| Parameter | Recorded value |
|---|---|
| Operating system | Ubuntu 22.04.5 LTS |
| Architecture | `aarch64` |
| ROS distribution | ROS 2 Humble |
| Middleware | `rmw_fastrtps_cpp` |
| ROS base package | `ros-humble-ros-base` |
| Project workspace | `~/Autonomous-ISR-VTOL` |
| Source directory | `~/Autonomous-ISR-VTOL/src` |

### 3.4 Install ROS 2 repository prerequisites

```bash
sudo apt install -y software-properties-common curl gnupg lsb-release
```

### 3.5 Install the ROS 2 repository key

```bash
sudo curl -fsSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
  -o /usr/share/keyrings/ros-archive-keyring.gpg
```

### 3.6 Add the ROS 2 repository

```bash
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" \
  | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
```

The repository was configured for Ubuntu `jammy`.

### 3.7 Update package indexes and install ROS 2 Humble

```bash
sudo apt update
sudo apt install -y ros-humble-ros-base
```

The ROS 2 Humble base package was successfully installed.

### 3.8 Load and verify the ROS 2 environment

```bash
source /opt/ros/humble/setup.bash
echo "$ROS_DISTRO"
```

Recorded result:

```text
humble
```

The installation was also inspected using:

```bash
ros2 doctor --report
```

The recorded report identified:

```text
ROS 2 distribution: humble
Distribution status: active
Middleware: rmw_fastrtps_cpp
Platform: Linux aarch64
```

###  QGCS launching
```bash
  cd ~/dev/qgroundcontrol
  ./build/Release/QGroundControl

```

### 3.9 Install ROS 2 demonstration nodes

The initial attempt to run the publisher failed because `demo_nodes_cpp` was not installed:

```text
Package 'demo_nodes_cpp' not found
```

The package was installed:

```bash
sudo apt install -y ros-humble-demo-nodes-cpp
```

### 3.10 Validate publisher and subscriber communication

Terminal 1:

```bash
source /opt/ros/humble/setup.bash
ros2 run demo_nodes_cpp talker
```

The publisher produced messages such as:

```text
Publishing: 'Hello World: 1'
```

Terminal 2:

```bash
source /opt/ros/humble/setup.bash
ros2 run demo_nodes_cpp listener
```

The subscriber received messages such as:

```text
I heard: [Hello World: 245]
I heard: [Hello World: 252]
```

This verified basic ROS 2 publisher/subscriber communication on the Jetson.

### 3.11 Persist the ROS 2 environment

The ROS 2 environment was added to the user's shell startup file:

```bash
echo 'source /opt/ros/humble/setup.bash' >> ~/.bashrc
source ~/.bashrc
```

Verify:

```bash
echo "$ROS_DISTRO"
```

The recorded result was:

```text
humble
```

A new SSH session was also checked with the ROS 2 environment available.

### 3.12 Install ROS 2 development tools

```bash
sudo apt install -y \
  python3-colcon-common-extensions \
  python3-rosdep \
  python3-vcstool \
  git \
  build-essential
```

The recorded development environment included `colcon`, `rosdep`, `vcstool`, Git and C/C++ build tools.

### 3.13 Initialize rosdep

```bash
sudo rosdep init
rosdep update
```

The dependency database update completed successfully.

### 3.14 Create the project workspace

```bash
mkdir -p ~/Autonomous-ISR-VTOL/src
cd ~/Autonomous-ISR-VTOL
```

The workspace was created at:

```text
~/Autonomous-ISR-VTOL
```

### 3.15 Build the workspace

```bash
colcon build
```

Recorded result:

```text
Summary: 0 packages finished
```

The build completed successfully. The workspace did not yet contain project packages, so no application package compilation was performed.

### 3.16 Persist the workspace environment

The workspace setup was added to the shell startup file:

```bash
echo 'source ~/Autonomous-ISR-VTOL/install/setup.bash' >> ~/.bashrc
```

The workspace environment was configured for subsequent shells.

### 3.17 P0.1 configuration summary

| Component | Recorded configuration |
|---|---|
| OS | Ubuntu 22.04.5 LTS |
| Architecture | `aarch64` |
| ROS distribution | ROS 2 Humble |
| Middleware | `rmw_fastrtps_cpp` |
| ROS base | `ros-humble-ros-base` |
| Demo package | `ros-humble-demo-nodes-cpp` |
| Dependency tool | `rosdep` |
| Build tool | `colcon` |
| Version control | Git |
| C/C++ build tools | `build-essential` |
| Workspace | `~/Autonomous-ISR-VTOL` |
| Source directory | `~/Autonomous-ISR-VTOL/src` |
| ROS environment | `/opt/ros/humble/setup.bash` |

### 3.18 P0.1 validation and result

| Validation | Recorded result | Status |
|---|---|---|
| ROS 2 installation | ROS 2 Humble active | PASS |
| Middleware | `rmw_fastrtps_cpp` | PASS |
| Publisher | Talker published messages | PASS |
| Subscriber | Listener received messages | PASS |
| Node communication | `/chatter` communication observed | PASS |
| Persistent ROS environment | `ROS_DISTRO=humble` in new SSH session | PASS |
| Development tools | `rosdep`, `colcon`, Git and build tools installed | PASS |
| Workspace creation | `~/Autonomous-ISR-VTOL` created | PASS |
| Workspace build | `colcon build`, zero packages | PASS — empty workspace |

**P0.1 result: PASS.** ROS 2 Humble and the basic development environment were installed and validated. No project-specific ROS 2 package was compiled during this stage.

---

## 4. P0.2 — QGroundControl–Jetson–ArduPilot Connection

### 4.1 Objective

Establish MAVLink communication between QGroundControl on the ROS PC and the ArduPilot flight controller connected to the Jetson over USB serial.

The working arrangement uses MAVROS / MAVROS Router on the Jetson and a UDP link to QGroundControl on the ROS PC.

### 4.2 MAVLink data path

```text
ArduPilot FCU
    |
    | USB serial, 115200 baud
    v
Jetson (192.168.55.1)
    |
    | MAVROS / MAVROS Router
    | UDP bind port: 14555
    | UDP destination: 192.168.55.100:14550
    v
ROS PC / Laptop (192.168.55.100)
    |
    | QGroundControl listening on UDP 14550
    v
Vehicle telemetry and status in QGC
```

The Jetson and ROS PC were on the same `192.168.55.0/24` network. Bidirectional ping had been verified.

### 4.3 Critical UDP endpoint

The recorded working endpoint was:

```text
udp://0.0.0.0:14555@192.168.55.100:14550
```

Interpretation:

- `0.0.0.0:14555` — MAVROS Router binds/listens on UDP port `14555` on the Jetson.
- `192.168.55.100:14550` — MAVLink packets are sent to QGroundControl on the ROS PC.

**Important:** `127.0.0.1` refers to the local machine where the process is running. Since MAVROS Router runs on the Jetson, `127.0.0.1:14550` points back to the Jetson, not to QGroundControl on the laptop. The earlier loopback destination was incorrect.

### 4.4 QGroundControl configuration — ROS PC

1. Start QGroundControl on the ROS PC.
2. Open **Application Settings → Comm Links**.
3. Create or select a UDP link:
   - Name: `Jetson_MAVLink`
   - Type: `UDP`
   - Listening port: `14550`
4. Connect the link.

The QGC process was observed listening on UDP `0.0.0.0:14550` (recorded PID `152783`). The listening port should remain `14550` for the recorded endpoint configuration.

### 4.5 MAVROS Router endpoint configuration — Jetson

Run these commands on the Jetson, where `/uas1/mavros_router` is running.

#### 4.5.1 Remove the earlier incorrect loopback endpoint

The troubleshooting session recorded the incorrect endpoint as ID `1008`:

```bash
ros2 service call /uas1/mavros_router/del_endpoint \
  mavros_msgs/srv/EndpointDel \
  "{id: 1008, url: 'udp://0.0.0.0:14555@127.0.0.1:14550', type: 1}"
```

Endpoint IDs are runtime-assigned. The ID `1008` is specific to the recorded troubleshooting session. When reproducing the setup, inspect the current diagnostics and use the actual endpoint ID and URL rather than assuming this ID remains valid.

#### 4.5.2 Add the correct GCS endpoint

```bash
ros2 service call /uas1/mavros_router/add_endpoint \
  mavros_msgs/srv/EndpointAdd \
  "{url: 'udp://0.0.0.0:14555@192.168.55.100:14550', type: 1}"
```

`type: 1` is `TYPE_GCS`.

The service response returns a newly assigned endpoint ID. Record that ID in the deployment log. Do not assume endpoint IDs persist across restarts.

### 4.6 Verify Jetson ↔ ROS PC network reachability

From the Jetson:

```bash
ping -c 4 192.168.55.100
```

From the ROS PC:

```bash
ping -c 4 192.168.55.1
```

Both directions were previously verified successfully.

### 4.7 Verify MAVROS Router endpoint status — Jetson

```bash
timeout 8 ros2 topic echo /diagnostics | grep -A 25 -B 2 "mavros_router"
```

Check that the GCS endpoint URL contains:

```text
udp://0.0.0.0:14555@192.168.55.100:14550
```

The source record identifies the following as expected healthy indicators:

- `message: ok`
- No increasing dropped-packet count
- Non-zero transmitted bytes when MAVLink traffic is being routed

### 4.8 Verify MAVROS FCU state — Jetson

```bash
ros2 topic echo /uas1/mavros/state --once
```

The earlier FCU connection state reported `connected: true`. At that earlier check the mode was `STABILIZE`; QGroundControl later displayed `Guided`.

### 4.9 Verify QGC UDP listener — ROS PC

```bash
sudo ss -uapne | grep -E '14550|14555'
```

On the ROS PC, QGC should appear listening on UDP `14550`. The Jetson's router socket is remote and should not be expected to appear in the ROS PC's local `ss` output.

### 4.10 Optional packet capture — ROS PC

Capture on the ROS PC's Jetson-facing network interface, not loopback:

```bash
sudo tcpdump -ni enx9a82a56e3ec8 'udp port 14550 or udp port 14555'
```

The earlier `tcpdump -ni lo ...` test captured zero packets because `lo` is the laptop's loopback interface; it does not carry packets arriving from the Jetson over the network.

### 4.11 Troubleshooting findings

| Observation | Explanation / action |
|---|---|
| QGC listens on `14550` | Correct for this setup; retain this port. |
| Router endpoint used `127.0.0.1:14550` | Incorrect because the router runs on Jetson. Use the ROS PC address `192.168.55.100:14550`. |
| Laptop `ss` showed QGC on `14550` but no `14555` | Expected; the router runs on Jetson. Inspect the router socket on Jetson if required. |
| Laptop `tcpdump` on `lo` captured zero packets | Wrong interface for Jetson-to-laptop traffic. Capture on `enx9a82a56e3ec8` or `any`. |
| Router diagnostics showed TX bytes but no RX bytes on the GCS endpoint | Router was transmitting toward the configured destination but had not received return traffic. Check destination IP and QGC listener. |
| Earlier endpoint `1003` used `udp://192.168.55.1:14550` and was deleted | This was a stale/incorrect endpoint removed during troubleshooting. Do not recreate it. |

### 4.12 Connection result and vehicle warnings

QGroundControl ultimately displayed the connected ArduPilot vehicle, telemetry, map position, and `Guided` mode.

The following vehicle warnings remained visible:

```text
Arm: RC not found
PreArm: Battery 1 low voltage failsafe
```

These are vehicle pre-arm/configuration warnings, not evidence of a failed MAVLink network connection. The vehicle remained unarmed. The warnings must be handled and verified independently; the successful GCS link does not clear them.

### 4.13 P0.2 final configuration summary

| Setting | Value |
|---|---|
| QGC host | ROS PC / laptop |
| QGC UDP listening port | `14550` |
| ROS PC address | `192.168.55.100` |
| ROS PC interface | `enx9a82a56e3ec8` |
| Jetson address | `192.168.55.1` |
| Jetson interface | `l4tbr0` |
| MAVROS Router UDP bind port | `14555` |
| Router GCS destination | `192.168.55.100:14550` |
| Router endpoint URL | `udp://0.0.0.0:14555@192.168.55.100:14550` |
| Router endpoint type | `1` (`TYPE_GCS`) |
| FCU serial baud | `115200` |

**Operational rule:** If the ROS PC or Jetson IP changes, update the router endpoint destination accordingly. Do not use `127.0.0.1` for a remote QGC host.

---

## 5. Consolidated Validation Matrix

| Area | Verification | Recorded result | Status |
|---|---|---|---|
| Linux / ROS 2 | Ubuntu target and architecture | Ubuntu 22.04.5 LTS, aarch64 | PASS |
| ROS 2 | ROS distribution | Humble active | PASS |
| ROS 2 | Middleware | `rmw_fastrtps_cpp` | PASS |
| ROS 2 | Publisher/subscriber | Talker and listener exchanged messages | PASS |
| ROS 2 | Persistent environment | ROS environment available in new SSH session | PASS |
| ROS 2 | Workspace | Created and `colcon build` completed with zero packages | PASS — empty workspace |
| Network | Jetson ↔ ROS PC | Bidirectional ping verified | PASS |
| QGC | UDP listener | QGC observed on UDP `14550` | PASS |
| MAVROS Router | GCS endpoint | Correct destination endpoint configured | PASS — recorded working configuration |
| MAVLink / QGC | Vehicle display | Telemetry and position displayed in QGC | PASS |
| QGC vehicle state | Mode | Guided displayed in QGC | OBSERVED |
| Vehicle arming | Armed state | Vehicle remained unarmed | NOT PERFORMED |

## 6. Known Limitations and Interpretation

1. **Jetson module naming:** P0.1 records Orin NX 16GB; P0.2 records Orin Nano. Resolve the physical module identity in the hardware inventory.
2. **Empty ROS 2 workspace:** the recorded `colcon build` completed with zero packages. It validates the workspace build invocation, not project application code.
3. **Vehicle warnings:** `RC not found` and `Battery 1 low voltage failsafe` remained visible. These are separate from GCS network connectivity.
4. **Vehicle state:** QGC displayed Guided mode, but the vehicle was not armed.
5. **Network endpoint IDs:** MAVROS Router endpoint IDs are runtime-assigned. Reinspect diagnostics after restarts rather than reusing recorded IDs blindly.
6. **IP dependency:** the GCS destination is explicitly configured as `192.168.55.100`. If network addressing changes, the endpoint must be updated.
7. **No flight-readiness conclusion:** successful ROS 2 communication and QGC telemetry do not establish vehicle readiness, navigation performance, or flight safety.

## 7. Final Conclusion

**P0.1 — ROS 2–Linux foundation: PASS.** ROS 2 Humble was installed and verified on the Jetson Linux environment. Basic talker/listener communication, middleware, environment setup and workspace creation were demonstrated.

**P0.2 — QGroundControl–Jetson–ArduPilot connection: PASS for the recorded communication path.** The Jetson and ROS PC had bidirectional network reachability. MAVROS Router was configured to send MAVLink to QGC at `192.168.55.100:14550`, and QGroundControl displayed the connected ArduPilot vehicle, telemetry, position and Guided mode.

**Overall result:** the Linux/ROS 2 foundation and QGroundControl telemetry connection were established in the recorded configuration. The vehicle remained unarmed, and pre-arm warnings remained unresolved. These results must not be interpreted as flight-readiness or autonomous-flight validation.

---

## Appendix A — Quick Reference

### A.1 Load ROS 2 Humble

```bash
source /opt/ros/humble/setup.bash
echo "$ROS_DISTRO"
```

### A.2 Run ROS 2 communication test

Terminal 1:

```bash
ros2 run demo_nodes_cpp talker
```

Terminal 2:

```bash
ros2 run demo_nodes_cpp listener
```

### A.3 Check workspace

```bash
cd ~/Autonomous-ISR-VTOL
colcon build
```

### A.4 Check Jetson ↔ ROS PC network

Jetson:

```bash
ping -c 4 192.168.55.100
```

ROS PC:

```bash
ping -c 4 192.168.55.1
```

### A.5 Check MAVROS Router diagnostics

Jetson:

```bash
timeout 8 ros2 topic echo /diagnostics | grep -A 25 -B 2 "mavros_router"
```

### A.6 Check MAVROS state

Jetson:

```bash
ros2 topic echo /uas1/mavros/state --once
```

### A.7 Check QGC UDP listener

ROS PC:

```bash
sudo ss -uapne | grep -E '14550|14555'
```

### A.8 Capture MAVLink UDP traffic

ROS PC:

```bash
sudo tcpdump -ni enx9a82a56e3ec8 'udp port 14550 or udp port 14555'
```

### A.9 Correct GCS endpoint

Jetson:

```bash
ros2 service call /uas1/mavros_router/add_endpoint \
  mavros_msgs/srv/EndpointAdd \
  "{url: 'udp://0.0.0.0:14555@192.168.55.100:14550', type: 1}"
```

Record the endpoint ID returned by the service. Do not assume it remains unchanged after a restart.