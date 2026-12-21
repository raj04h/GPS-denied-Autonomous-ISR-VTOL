# P0 — Hardware Integration & Platform Bring-up

## 1. Purpose

This document consolidates the platform bring-up records for the onboard compute environment, Intel RealSense D455 camera, and ZeroDrag Strix R0.1 flight controller.

The purpose of P0 is to establish that the hardware is detected by Linux and that the relevant device interfaces and software drivers are available to the ROS 2 system. It records the observed configuration, repeatable setup commands, verification evidence, limitations, and handover boundary to Sensor Management (SM).

P0 interface verification is not evidence of synchronized sensing, validated calibration, estimator accuracy, autonomous navigation performance, or flight readiness.

## 2. P0 Scope and Work Breakdown

| Work package | Scope | Recorded disposition |
|---|---|---|
| P0.3 — Compute platform bring-up | Jetson platform, operating system, JetPack/L4T, SSH access, CUDA and basic system checks | Bring-up reported established; hardware identity discrepancy requires confirmation |
| P0.4 — RealSense D455 | USB enumeration, V4L2, SDK, RGB/depth ROS 2 streams, CameraInfo, internal camera extrinsics, IMU availability | PARTIAL — RGB/depth interface available; USB 3.x not verified; D455 IMU unavailable |
| P0.5 — ZeroDrag Strix R0.1 FC | USB CDC ACM, persistent serial path, MAVLink, MAVROS, FC state and raw IMU stream | PASS — interface-level verification; no flight or actuator testing |

> **Numbering note:** The original Strix setup record is titled P0.4, which duplicates the D455 P0.4 identifier. This consolidated index uses **P0.5 (proposed)** for the Strix work package to avoid duplicate identifiers. Update the source document title only after the project document register is approved.

## 3. Consolidated Hardware Architecture

```text
                    Development Laptop
                           │
                     USB-C / SSH
                           │
                           ▼
                 Onboard Compute Platform
                   NVIDIA Jetson Orin
                           │
             ┌─────────────┴─────────────┐
             │                           │
          USB link                    USB link
             │                           │
             ▼                           ▼
      Intel RealSense D455       ZeroDrag Strix R0.1
        RGB + Depth camera          Flight Controller
             │                           │
       librealsense2                  MAVLink 2
             │                           │
      realsense2_camera                MAVROS
             │                           │
             └─────────────┬─────────────┘
                           ▼
                       ROS 2 Humble
```

The D455 and Strix were verified as separate USB-connected devices. Their independent interface checks do not establish common-clock timing or synchronized measurements.

## 4. P0.3 — Compute Platform Bring-up

### 4.1 Recorded platform baseline

The compute-platform setup notes report the following configuration:

| Parameter | Recorded value |
|---|---|
| Platform reported in setup notes | NVIDIA Jetson Orin NX 16GB |
| JetPack | 6.2.3 |
| Jetson Linux / L4T | R36.5.2 |
| Operating system | Ubuntu 22.04.5 LTS |
| Kernel | 5.15.199-tegra |
| Architecture | aarch64 |
| Root storage | NVMe, `/dev/nvme0n1p1` |
| Approximate NVMe capacity | 456 GB |
| CUDA | 12.6 (V12.6.68) |
| Compute capability | 8.7 |

The setup record also describes NVIDIA SDK Manager installation on an Ubuntu 22.04 host, recovery-mode detection (`0955:7323`) and normal device detection (`0955:7020`).

### 4.2 Host-to-Jetson access

The recorded USB network configuration was:

| Endpoint | Address |
|---|---|
| Development laptop | `192.168.55.100/24` |
| Jetson | `192.168.55.1/24` |

SSH access was established using:

```bash
ssh hraj@192.168.55.1
```

A convenience alias was configured:

```bash
ssh jetson
```

The SSH client configuration and key were stored under the user's home directory (`~/.ssh/config` and `~/.ssh/id_ed25519`).

### 4.3 Compute verification recorded

- CUDA test program compiled and executed on the Jetson.
- Reported CUDA device: Orin.
- Reported compute capability: 8.7.
- `tegrastats` was used for runtime platform monitoring.
- NVMe root storage was detected.
- Wi-Fi setup was not completed because the required Intel `iwlwifi` support was unavailable in the recorded environment.
- No external flight controller or camera integration was part of this compute-only setup stage.

### 4.4 Compute bring-up disposition

**Reported result: compute environment established.**

The setup notes establish a working Jetson software environment and basic CUDA execution. They do not constitute a sustained thermal, power, GPU-load, storage-endurance, or system-level reliability qualification.

### 4.5 Platform identity discrepancy — must remain open

The P0.3 setup filename says **Jetson Orin Nano**, while the setup content and the D455/Strix integration records identify **Jetson Orin NX 16GB**. Other project records also contain Orin Nano references.

These are distinct hardware variants. Do not treat their compute, memory, power, or performance baselines as interchangeable. Confirm the physical module fitted to the current platform and update the authoritative hardware inventory before freezing the configuration baseline.

## 5. P0.4 — Intel RealSense D455 Setup

### 5.1 Objective

Establish the Intel RealSense D455 interface with the Jetson and ROS 2 Humble. The recorded verification covered USB enumeration, Linux video interfaces, SDK detection, RGB/depth acquisition, ROS 2 topics, camera information, internal RGB/depth extrinsics, device identity, USB transport and IMU availability.

### 5.2 Recorded configuration

| Parameter | Recorded value |
|---|---|
| Camera | Intel RealSense D455 |
| USB VID:PID | `8086:0b5c` |
| Firmware | `5.17.0.9` |
| Product ID / line | `0B5C` / D400 |
| SDK | librealsense2 2.58.4 |
| ROS wrapper | RealSense ROS 4.58.4 |
| ROS 2 | Humble |
| Configured RGB | 640 × 480, 15 Hz, RGB8 |
| Configured Depth | 640 × 480, 15 Hz, Z16 / `16UC1` |
| Hardware IMU identified by SDK | BMI085 |

### 5.3 USB and Linux interface verification

The D455 was detected with:

```bash
lsusb
```

Recorded USB identity:

```text
VID:PID = 8086:0b5c
```

USB topology was inspected using:

```bash
lsusb -t
```

The recorded link speed was `480M`, corresponding to USB 2.0 operation. USB 3.x operation was **not verified** with the available hardware/cable configuration.

The Linux V4L2 interfaces were inspected using:

```bash
v4l2-ctl --list-devices
```

The D455 exposed `/dev/video0` through `/dev/video5`. Direct V4L2 RGB and depth capture tests successfully acquired frames.

### 5.4 Software installation

The recorded ROS Humble packages were installed using:

```bash
sudo apt install -y ros-humble-librealsense2

sudo apt install -y \
    ros-humble-realsense2-camera \
    ros-humble-realsense2-description
```

### 5.5 ROS 2 driver launch

```bash
source /opt/ros/humble/setup.bash

ros2 launch realsense2_camera rs_launch.py \
    enable_color:=true \
    enable_depth:=true \
    enable_infra1:=false \
    enable_infra2:=false \
    enable_gyro:=true \
    enable_accel:=true
```

The driver identified the D455 and reported that the RealSense node was up. Although gyro and accelerometer enable flags were supplied, this did **not** result in usable D455 IMU streams.

### 5.6 Verified ROS 2 interfaces

The recorded camera topics were:

```text
/camera/camera/color/image_raw
/camera/camera/depth/image_rect_raw
/camera/camera/color/camera_info
/camera/camera/depth/camera_info
/camera/camera/color/metadata
/camera/camera/depth/metadata
/camera/camera/extrinsics/depth_to_color
/camera/camera/extrinsics/depth_to_depth
```

Useful inspection commands:

```bash
ros2 topic list | grep '^/camera/camera/' | sort

ros2 topic hz /camera/camera/color/image_raw

ros2 topic hz /camera/camera/depth/image_rect_raw
```

The RGB and depth streams initially measured approximately 15 Hz. Later observations under the USB 2.0 link showed lower effective throughput and transport stalls, including approximately 10.6–12.5 Hz RGB windows and approximately 12.1 Hz depth windows.

A recorded depth dataset contained:

| Metric | Recorded value |
|---|---:|
| Image dimensions | 640 × 480 |
| Total pixels | 307,200 |
| Non-zero depth pixels | 250,423 |
| Minimum depth value | 0 |
| Maximum depth value | 14,450 |
| Mean depth value | 1,692.69 |

This supports that the depth topic carried actual depth measurements in the captured dataset.

### 5.7 Internal camera extrinsics

The driver exposed:

```text
/camera/camera/extrinsics/depth_to_color
/camera/camera/extrinsics/depth_to_depth
```

The recorded depth-to-color translation was approximately:

```text
[-0.059, -0.000, 0.000] m
```

with rotation close to identity.

This is the D455's **internal depth-camera-to-color-camera calibration**. It is not the physical UAV body-to-camera transform and must not be used as evidence that `base_link → camera` extrinsics have been calibrated.

### 5.8 D455 IMU investigation

The SDK identified the D455 IMU hardware as BMI085, and the device exposed a HID endpoint at `/dev/hidraw0`. A HID report descriptor was readable, but no usable motion reports were observed during the recorded test.

The RealSense driver reported HID motion-sensor failure and did not expose usable gyro/accelerometer profiles. No D455 gyro, accelerometer, or combined IMU ROS 2 topics were available.

**Disposition: PARTIAL / BLOCKED.** The IMU hardware was identified, but the data path was unavailable in the tested configuration. No conclusion was made that the physical BMI085 device is defective.

### 5.9 D455 validation summary

| Test | Recorded result | Status |
|---|---|---|
| USB enumeration | D455 detected (`8086:0b5c`) | PASS |
| Linux V4L2 interfaces | `/dev/video0`–`/dev/video5` | PASS |
| USB link | 480M / USB 2.0 | PASS — USB 2.0 detected |
| USB 3.x operation | Not achieved / not verified | NOT VERIFIED |
| Device identity and firmware | D455, firmware 5.17.0.9 | PASS |
| SDK detection | One D455 detected | PASS |
| Direct RGB acquisition | Frames captured | PASS |
| Direct depth acquisition | Frames captured | PASS |
| ROS 2 RGB and depth | Topics and image data observed | PASS, with throughput limitation |
| CameraInfo | RGB and depth CameraInfo available | PASS |
| Internal depth-to-color extrinsic | Available | PASS |
| D455 IMU hardware identification | BMI085 identified | PASS |
| D455 IMU data | No usable motion reports / ROS topics | PARTIAL / BLOCKED |

### 5.10 D455 result

**PARTIAL — D455 integrated as a ROS 2 RGB + depth perception sensor.**

The current validated use is RGB and depth acquisition. USB 2.0 transport limits observed throughput and caused occasional stalls. USB 3.x operation remains unverified. The D455 IMU is not an available ROS 2 sensor input in this configuration.

The D455 hardware-interface work was considered closed for the currently available RGB/depth configuration, with the limitations above retained.

## 6. P0.5 — ZeroDrag Strix R0.1 Flight Controller Setup

### 6.1 Objective and verification boundary

Establish and verify the Jetson-to-Strix USB interface, Linux serial identification, MAVLink communication, MAVROS integration, FC state visibility and raw IMU telemetry through ROS 2.

**Verification scope:** hardware and ROS 2 interface only. No arming, actuator, setpoint, or flight testing was performed.

### 6.2 Recorded configuration

| Parameter | Recorded value |
|---|---|
| Flight controller | ZeroDrag Strix R0.1 |
| Firmware | ArduCopter V4.6.1 |
| USB VID:PID | `1209:5740` |
| Linux driver | `cdc_acm` |
| ROS 2 | Humble |
| MAVLink protocol | MAVLink 2 |
| ROS namespace | `/uas1` |
| MAVROS test baud | 115200 |
| Configured target system | 1 |
| Configured target component | 1 |

The Jetson baseline in the Strix report is NVIDIA Jetson Orin NX 16GB, Ubuntu 22.04.5 LTS, aarch64 and Jetson Linux R36.5.2.

### 6.3 USB and serial verification

The FC was detected using:

```bash
lsusb
```

Recorded USB identity:

```text
1209:5740
```

The device exposed:

```text
/dev/ttyACM0
/dev/ttyACM1
```

Persistent device paths were inspected using:

```bash
ls -l /dev/serial/by-id/
```

The preferred interface for the recorded tests was:

```text
/dev/serial/by-id/usb-ArduPilot_Zerodrag_Strix_R0.1_310032001551343131393036-if00
```

It resolved to `/dev/ttyACM0`. A second `if02` interface resolved to `/dev/ttyACM1`. The exact physical/firmware role mapping of both CDC interfaces was not independently established.

### 6.4 MAVLink verification

A direct `pymavlink` test received a valid heartbeat. The recorded heartbeat identified:

| Field | Observed value |
|---|---|
| System ID | 1 |
| Component ID | 0 |
| Autopilot | ArduPilot |
| Vehicle type | Quadrotor |

MAVROS subsequently identified the flight controller as ArduCopter V4.6.1 / `Zerodrag_Strix_R0.1`.

**Configuration distinction:** the direct heartbeat reported component ID `0`, while the successful MAVROS command was configured with target component `1`. These are separate recorded observations; do not silently treat them as equivalent.

### 6.5 MAVROS installation

```bash
sudo apt install -y \
    ros-humble-mavros \
    ros-humble-mavros-extras \
    ros-humble-mavros-msgs
```

The package prefix was verified as `/opt/ros/humble`.

### 6.6 Recorded MAVROS launch configuration

```bash
source /opt/ros/humble/setup.bash

ros2 run mavros mavros_node \
  --ros-args \
  -r __ns:=/uas1 \
  -p fcu_url:=/dev/serial/by-id/usb-ArduPilot_Zerodrag_Strix_R0.1_310032001551343131393036-if00:115200 \
  -p fcu_protocol:=v2.0 \
  -p tgt_system:=1 \
  -p tgt_component:=1
```

The direct `mavros_node` invocation was used after the initial `apm.launch` test experienced connection/request timeouts.

### 6.7 Verify FC state and ROS 2 interfaces

The recorded FC state from:

```bash
ros2 topic echo /uas1/mavros/state --once
```

was:

```yaml
connected: true
armed: false
guided: false
manual_input: true
mode: STABILIZE
system_status: 3
```

The MAVROS topic graph included:

```text
/uas1/mavros/state
/uas1/mavros/imu/data_raw
/uas1/mavros/imu/data
/uas1/mavros/imu/mag
/uas1/mavros/battery
/uas1/mavros/estimator_status
/uas1/mavros/time_reference
/uas1/mavros/timesync_status
```

Topic existence alone does not prove message delivery.

### 6.8 Raw IMU telemetry verification

A MAVLink `MAV_CMD_SET_MESSAGE_INTERVAL` request was issued for:

| Parameter | Recorded value |
|---|---|
| Message | `RAW_IMU` |
| Message ID | 27 |
| Requested interval | 20,000 microseconds |
| Requested rate | 50 Hz |

The request successfully enabled the RAW_IMU stream in the recorded test.

The ROS 2 raw IMU topic was:

```text
/uas1/mavros/imu/data_raw
```

Inspect one message:

```bash
ros2 topic echo /uas1/mavros/imu/data_raw --once
```

Measure the publication rate:

```bash
ros2 topic hz /uas1/mavros/imu/data_raw
```

Recorded rate measurements included 49.919 Hz and 49.940 Hz. The message type was `sensor_msgs/msg/Imu`, with angular velocity, linear acceleration, covariance fields and `base_link` frame information.

A separate 60-second direct `pymavlink` test, performed with MAVROS stopped, recorded 3,071 messages and 59 heartbeats, at approximately 51.18 messages/s.

### 6.9 Serial-port ownership constraint

MAVROS and a direct `pymavlink` test must not access the same FC serial interface simultaneously. Stop one client cleanly before starting another. The custom command:

```bash
ros2 run sensor_node strix_imu_publisher
```

appeared in the original notes, but its presence does not establish that it is required or that it was part of the verified MAVROS data path. Inspect its implementation and serial-port ownership before using it.

### 6.10 Strix validation summary

| Test | Recorded result | Status |
|---|---|---|
| USB enumeration | `1209:5740` detected | PASS |
| Linux serial interfaces | `/dev/ttyACM0`, `/dev/ttyACM1` | PASS |
| Persistent device identity | `if00` path verified | PASS |
| CDC driver | `cdc_acm` | PASS |
| Direct MAVLink | Heartbeat received | PASS |
| FC identity | ArduCopter V4.6.1 / Strix R0.1 | PASS |
| MAVROS installation | ROS 2 package available | PASS |
| MAVROS connection | `connected: true` | PASS |
| FC state topic | State message received | PASS |
| Raw IMU message | `/uas1/mavros/imu/data_raw` received | PASS |
| Raw IMU rate | Approximately 49.9 Hz | PASS |
| Processed IMU | `/uas1/mavros/imu/data` not established as a valid data source | NOT VERIFIED |
| Flight / actuator testing | Not performed | OUT OF SCOPE |

### 6.11 Strix result

**PASS — ZeroDrag Strix R0.1 hardware interface verified at USB, MAVLink and MAVROS/ROS 2 interface levels.**


The raw IMU stream was observed at approximately 50 Hz during the recorded test. This does not establish end-to-end unit and axis correctness, timestamp accuracy, sensor noise characteristics, camera–IMU synchronization, estimator suitability, or flight readiness.

## 7. Consolidated P0 Acceptance Matrix

| Subsystem | Verified capability | Limitations / open items | P0 disposition |
|---|---|---|---|
| Jetson compute | Linux/JetPack environment, SSH access, CUDA test and basic platform checks reported | Confirm Orin NX vs Orin Nano physical module; no full reliability qualification | Bring-up established; identity confirmation open |
| RealSense D455 | USB detection, V4L2, SDK, RGB/depth ROS 2 streams, CameraInfo and internal RGB/depth extrinsic | USB 2.0 only in recorded setup; throughput stalls; IMU unavailable; body-camera extrinsic not established | PARTIAL |
| ZeroDrag Strix R0.1 | USB CDC ACM, persistent serial path, MAVLink heartbeat, MAVROS state and raw IMU near 50 Hz | Component-ID distinction, occasional earlier heartbeat interruptions, processed IMU unverified, units/axes/timing not qualified | PASS at interface level |

## 8. Cross-System Limitations

The following must remain explicit when interpreting the P0 results:

1. **Compute module identity:** the setup filename and project records contain both Orin Nano and Orin NX references. Resolve against the physical hardware.
2. **D455 transport:** the observed 480M link is USB 2.0. Lower effective stream rates and transport stalls were observed in later measurement windows.
3. **D455 IMU:** BMI085 hardware was identified, but no usable motion reports or ROS 2 IMU topics were available in the tested configuration.
4. **Strix IMU:** raw IMU delivery through MAVROS was observed near 50 Hz. This does not validate all units, axes, timestamps, bias/noise parameters or estimator suitability.
5. **Serial ownership:** one process at a time should own the Strix serial interface.
6. **Calibration boundary:** D455 depth-to-color extrinsics are internal camera calibration, not camera-to-UAV-body calibration.
7. **Synchronization boundary:** independent camera and IMU delivery does not establish measurement-time synchronization.
8. **Flight boundary:** no arming, actuator, setpoint or flight testing was performed as part of these interface checks.

## 9. Handover to Sensor Management

P0 establishes the hardware and software interfaces required for the next sensor-management activities. The following work belongs to SM and must not be represented as completed by P0:

| Sensor Management workstream | Required follow-on |
|---|---|
| SM-A — Acquisition & Interface | Consolidate sensor acquisition paths, ROS 2 message interfaces, package/launch ownership and source provenance |
| SM-B — Timing & Synchronization | Characterize timestamp provenance, clock domains, offsets, drift, arrival gaps and measurement-time alignment |
| SM-C — Calibration & Coordinate Frames | Validate camera intrinsics, IMU characterization, physical sensor-to-body transforms, camera–IMU extrinsics and TF conventions |
| SM-D — Sensor Health & Data Integrity | Validate stream health, stale-data/gap detection, interruption/recovery and recorded-data integrity |
| SM-E — Integrated Acceptance | Verify integrated sensor behavior against explicit acceptance criteria and retain unresolved limitations |

### 9.1 Required evidence before downstream estimation

Before relying on the sensor inputs for VIO, SLAM or state estimation, the project must establish, with separate evidence:

- Active camera and IMU timestamp semantics and clock domains.
- Camera-to-host and FCU-to-host clock relationships, including offset, drift and uncertainty.
- Measurement-time alignment, not merely callback-arrival correlation or software pairing.
- Validated camera intrinsics and depth configuration.
- IMU units, axis convention, frame ID, bias/noise characterization and timestamp behavior.
- Physical camera-to-body and IMU-to-body transforms.
- Repeatable integrated datasets with documented data integrity.

## 10. Final P0 Conclusion

The recorded work establishes the basic hardware bring-up and interface foundation:

- The Jetson compute environment was brought up and basic CUDA execution was demonstrated; the exact Orin module identity must be reconciled.
- The RealSense D455 was integrated as an RGB + depth ROS 2 sensor, with USB 2.0 throughput limitations and unavailable IMU data explicitly retained.
- The ZeroDrag Strix R0.1 was integrated through USB, MAVLink and MAVROS, with raw IMU data observed at approximately 50 Hz.

**Overall P0 status: hardware-interface foundation established, with documented partial items and configuration discrepancies.**

This conclusion is limited to the evidence recorded in the P0 setup reports. It is not a claim of complete sensor synchronization, calibration acceptance, state-estimation performance, autonomous navigation accuracy, or flight readiness.

---

## Appendix A — Quick Reference Commands

### A.1 Jetson access

```bash
ssh hraj@192.168.55.1
```

### A.2 D455 verification

```bash
lsusb
lsusb -t
v4l2-ctl --list-devices

source /opt/ros/humble/setup.bash

ros2 launch realsense2_camera rs_launch.py \
    enable_color:=true \
    enable_depth:=true \
    enable_infra1:=false \
    enable_infra2:=false \
    enable_gyro:=true \
    enable_accel:=true
```

In another sourced ROS 2 terminal:

```bash
ros2 topic list | grep '^/camera/camera/' | sort
ros2 topic hz /camera/camera/color/image_raw
ros2 topic hz /camera/camera/depth/image_rect_raw
```

### A.3 Strix / MAVROS verification

```bash
lsusb
ls -l /dev/ttyACM*
ls -l /dev/serial/by-id/

source /opt/ros/humble/setup.bash

ros2 run mavros mavros_node \
  --ros-args \
  -r __ns:=/uas1 \
  -p fcu_url:=/dev/serial/by-id/usb-ArduPilot_Zerodrag_Strix_R0.1_310032001551343131393036-if00:115200 \
  -p fcu_protocol:=v2.0 \
  -p tgt_system:=1 \
  -p tgt_component:=1
```

In another sourced ROS 2 terminal:

```bash
ros2 topic echo /uas1/mavros/state --once
ros2 topic echo /uas1/mavros/imu/data_raw --once
ros2 topic hz /uas1/mavros/imu/data_raw
```

**Operational caution:** Do not run a direct `pymavlink` serial reader concurrently with MAVROS on the same serial device.