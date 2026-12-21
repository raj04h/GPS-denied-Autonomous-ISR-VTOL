# SMA.1 — Camera + IMU Integration

## 1. Purpose

SM-A establishes a traceable record of:

1. Which sensors and compute components form the acquisition layer.
2. How RGB, Depth and IMU data enter ROS 2.
3. Which ROS 2 topics and message types are exposed.
4. Which acquisition paths are authoritative, independent or only inspected in source.
5. What is known about message timestamps, frame IDs, units and covariance.
6. Which command-line procedures are used to inspect and verify the acquisition interfaces.

SM-A is an acquisition and interface workstream. It does not establish temporal synchronization, geometric calibration, sensor fault recovery or complete system acceptance.

**Important interpretation:** A command shown in this document is either (a) a command preserved in project records, or (b) a recommended inspection command for reproducing/confirming an interface. The document labels these separately. A command being documented does not mean it was executed successfully in the historical test.

---

## 2. Scope and ownership

### 2.1 Included in SM-A

- Hardware and software identification.
- RealSense RGB and Depth acquisition interfaces.
- Strix MAVLink `RAW_IMU` acquisition path.
- MAVROS and custom MAVLink-to-ROS 2 IMU interface identification.
- ROS 2 topic and message-type inventory.
- Package, executable-entry-point and launch-file source inspection.
- Acquisition-path and data-provenance documentation.
- Timestamp, frame, unit and covariance provenance, including explicit unknowns.

### 2.2 Excluded from SM-A

| Engineering requirement | Owning workstream |
|---|---|
| RGB–Depth and camera–IMU timing/synchronization | SM-B |
| Camera intrinsics/extrinsics validation | SM-C |
| IMU bias, noise, scale and physical-axis characterization | SM-C |
| Camera–IMU rigid transform and complete physical TF validation | SM-C |
| Sensor availability, stale-data, fault and recovery qualification | SM-D |
| Integrated sensor subsystem acceptance | SM-E |

A health-monitor interface may be consumed by SM-D. Health-monitor implementation and qualification are not SM-A deliverables.

---

## 3. Hardware and software baseline

| Component | Recorded configuration |
|---|---|
| Onboard compute | NVIDIA Jetson Orin NX |
| Camera | Intel RealSense D455 |
| Camera serial | `235422301824` |
| Camera firmware | `5.17.0.9` |
| Flight controller / IMU source | ZeroDrag Strix R0.1 / ArduPilot |
| Operating system | Ubuntu (project records elsewhere specify Ubuntu 22.04) |
| Middleware | ROS 2 Humble |
| Camera driver | `realsense2_camera` |
| MAVLink bridge | MAVROS and a separately reviewed custom publisher |

**Platform note:** SM-A's source record identifies Orin NX. The project later records the deployed onboard computer as Orin NX. Do not substitute Orin Nano in this baseline.

**Hardware identity note:** Camera serial and firmware are recorded in the SM-A planning/evidence record. They identify the documented camera instance; verify them again if hardware is replaced.

---

## 4. Acquisition architecture

### 4.1 Camera path

```text
Intel RealSense D455
        |
        v
realsense2_camera ROS 2 driver
        |
        +--> /camera/camera/color/image_raw
        |       sensor_msgs/msg/Image
        |
        +--> /camera/camera/depth/image_rect_raw
                sensor_msgs/msg/Image

Optional aligned-depth interface recorded in later camera integration evidence:
        /camera/camera/aligned_depth_to_color/image_raw
        sensor_msgs/msg/Image
```

The RealSense driver is started separately from the sensor-management launch file.

### 4.2 IMU paths — keep them distinct

The project contains more than one Strix IMU acquisition path. They must not be merged into one claimed pipeline without evidence.

**Path A — MAVROS RAW_IMU**

```text
ZeroDrag Strix / ArduPilot
        |
        | MAVLink RAW_IMU
        v
      MAVROS
        |
        v
/uas1/mavros/imu/data_raw
sensor_msgs/msg/Imu
```

Project verification records report RAW_IMU delivery at approximately **49.94 Hz** (about 50 Hz).

The processed topic `/uas1/mavros/imu/data` was reported silent in an earlier verification record. Do not describe it as operational based on the raw-topic result.

**Path B — custom MAVLink-to-ROS 2 publisher**

```text
ZeroDrag Strix / ArduPilot
        |
        | MAVLink RAW_IMU over serial
        v
custom node: strix_imu_publisher
        |
        v
/sensor/imu
sensor_msgs/msg/Imu
```

The source implementation was inspected. Runtime delivery of `/sensor/imu` was not established by the SM-A source record.

**Path C — direct MAVLink CSV logger**

The direct CSV logger is a separate recording path. Successful CSV logging does not prove that MAVROS or the custom ROS 2 publisher is publishing.

**Serial ownership caution:** MAVROS and a separate `pymavlink` process must not concurrently open the same FCU serial interface unless the system is deliberately configured for serial sharing/routing. The records establish separate test paths; they do not establish simultaneous use of the same serial endpoint.

---

## 5. ROS 2 interface inventory

| Topic | Message type | Source / purpose | Evidence classification |
|---|---|---|---|
| `/camera/camera/color/image_raw` | `sensor_msgs/msg/Image` | D455 RGB | Interface identified; later camera integration record reports acquisition verified |
| `/camera/camera/depth/image_rect_raw` | `sensor_msgs/msg/Image` | D455 native Depth | Interface identified; later camera integration record reports acquisition verified |
| `/camera/camera/aligned_depth_to_color/image_raw` | `sensor_msgs/msg/Image` | Depth aligned to Color | Additional interface recorded in later camera integration evidence |
| `/uas1/mavros/imu/data_raw` | `sensor_msgs/msg/Imu` | MAVROS RAW_IMU | Delivery demonstrated; approximately 49.94 Hz |
| `/uas1/mavros/imu/data` | `sensor_msgs/msg/Imu` | MAVROS processed IMU | Previously reported silent; do not mark verified |
| `/sensor/imu` | `sensor_msgs/msg/Imu` | Custom `strix_imu_publisher` | Source interface identified; runtime delivery not established by core SM-A record |
| `/sensor_management/health` | `std_msgs/msg/String` | JSON health status | Historical source/interface review; implementation/qualification owned by SM-D |

Topic presence in source code is not proof of a live publisher. Confirm the live ROS graph and message delivery using the commands in Section 8.

---

## 6. Camera acquisition — RealSense D455

### 6.1 Recorded launch command

The following D455 launch command is preserved in the later camera integration handover. It starts RGB, Depth and aligned Depth acquisition:

```bash
source /opt/ros/humble/setup.bash

ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true \
  enable_depth:=true \
  align_depth.enable:=true
```

Run this in a dedicated terminal on the Jetson. The RealSense driver is separate from the sensor-management package launch.

### 6.2 Expected/recorded interfaces

| Topic | Message type | Meaning |
|---|---|---|
| `/camera/camera/color/image_raw` | `sensor_msgs/msg/Image` | RGB image |
| `/camera/camera/depth/image_rect_raw` | `sensor_msgs/msg/Image` | Native Depth image |
| `/camera/camera/aligned_depth_to_color/image_raw` | `sensor_msgs/msg/Image` | Depth registered to Color |

Camera `CameraInfo` interfaces are also provided by the RealSense driver; exact topic names should be read from the live graph rather than assumed.

### 6.3 What the command is intended to achieve

- Source the ROS 2 Humble environment so the ROS 2 CLI and package launch system are available.
- Start the RealSense ROS 2 driver.
- Enable the RGB stream.
- Enable the Depth stream.
- Enable the driver’s Depth-to-Color alignment processing.
- Expose the resulting image streams as ROS 2 topics.

### 6.4 What this does not establish

- It does not prove camera–IMU synchronization.
- It does not independently validate camera intrinsics or depth accuracy.
- It does not establish the camera's physical transform to the vehicle body.
- Enabling aligned Depth is software registration; it is not a substitute for calibration acceptance.

---

## 7. IMU acquisition — Strix / MAVLink / ROS 2

### 7.1 MAVROS RAW_IMU evidence

The project verification record establishes:

- Jetson Orin NX environment verified.
- ROS 2 Humble environment verified.
- Strix USB serial connection verified.
- MAVROS connection to ArduPilot verified.
- MAVROS IMU plugin identified.
- MAVLink `RAW_IMU` delivery verified.
- `/uas1/mavros/imu/data_raw` rate approximately 49.94 Hz.
- `/uas1/mavros/imu/data` previously reported silent.

The exact MAVROS launch command and complete parameter set are not included in the core SM-A source record. Do not invent a MAVROS launch invocation or serial-port argument in this report.

### 7.2 Custom publisher source review

The custom node was identified as `strix_imu_publisher`, with `/sensor/imu` as its ROS 2 output interface.

The reviewed implementation characteristics recorded in the project are:

| Property | Source-level behavior / caveat |
|---|---|
| Input | MAVLink `RAW_IMU` |
| Output | `/sensor/imu`, `sensor_msgs/msg/Imu` |
| Default frame | `strix_imu_link` |
| Acceleration conversion | `raw_accel * 9.80665 / 1000.0`; assumes source units are milligravity |
| Gyroscope conversion | `raw_gyro / 1000.0`; assumes source units are milliradians/second |
| Orientation | Not populated; `orientation_covariance[0] = -1.0` |
| Angular velocity covariance | Defaults to zero in the reviewed implementation |
| Linear acceleration covariance | Defaults to zero in the reviewed implementation |
| ROS timestamp | Generated at processing time from the node clock, not copied from MAVLink `time_usec` |
| Polling timer | 5 ms timer; this alone does not prove a 200 Hz publication rate |

**Interpretation constraints:**

- Unit conversion is conditional on the assumed source units. Validate the upstream MAVLink definition and actual payload semantics before using the values in an estimator.
- Zero covariance values must not be interpreted as zero measurement uncertainty.
- `orientation_covariance[0] = -1.0` indicates orientation is unavailable/invalid in the ROS IMU message convention.
- A populated `frame_id` is a label, not proof that physical axes are aligned with the vehicle.
- A host processing timestamp is not the same as the original sensor measurement timestamp.

---

## 8. Command reference — inspect and verify acquisition

This section separates commands that are preserved as executed in project records from safe, repeatable ROS 2 inspection commands. Run inspection commands in a new terminal while the relevant driver/publisher is running.

### 8.1 Source the ROS 2 environment

```bash
source /opt/ros/humble/setup.bash
```

**Purpose:** Add the ROS 2 Humble environment to the current shell so commands such as `ros2 topic`, `ros2 node` and `ros2 launch` can find the ROS installation.

If using the project's workspace, source its install overlay as well:

```bash
source ~/sensor_ws/install/setup.bash
```

**Purpose:** Make packages built in `~/sensor_ws` discoverable in this shell. The workspace path is recorded in the later camera/LiDAR integration handover; use the actual workspace path on the machine if it differs.

### 8.2 List the live ROS 2 topics

```bash
ros2 topic list
```

**Purpose:** Display topics currently present in the ROS graph. Use this to check whether expected camera and IMU topic names are visible.

A topic appearing in the list does not by itself prove that messages are arriving.

### 8.3 Inspect a topic's type and endpoints

```bash
ros2 topic info /camera/camera/color/image_raw
ros2 topic info /camera/camera/depth/image_rect_raw
ros2 topic info /uas1/mavros/imu/data_raw
ros2 topic info /sensor/imu
```

**Purpose:** Inspect the ROS topic type and publisher/subscriber endpoint counts. Run the command for the interfaces relevant to the active test.

Expected message types from the project interface record:

- Camera RGB and Depth: `sensor_msgs/msg/Image`
- IMU: `sensor_msgs/msg/Imu`

If a topic is absent, or has no publisher, record that result rather than treating the source-code declaration as runtime evidence.

### 8.4 Inspect the message schema and one sample

```bash
ros2 topic echo /camera/camera/color/image_raw --once
ros2 topic echo /camera/camera/depth/image_rect_raw --once
ros2 topic echo /uas1/mavros/imu/data_raw --once
```

For the custom publisher, only run this if that node is intentionally started:

```bash
ros2 topic echo /sensor/imu --once
```

**Purpose:** Receive one message and inspect its header and payload metadata, including `header.stamp`, `header.frame_id`, dimensions/encoding for images, or vector/covariance fields for IMU messages.

A successful one-message echo demonstrates message delivery at that moment. It does not establish sustained rate, timestamp correctness, unit correctness or physical calibration.

### 8.5 Measure topic publication rate

```bash
ros2 topic hz /camera/camera/color/image_raw
ros2 topic hz /camera/camera/depth/image_rect_raw
ros2 topic hz /uas1/mavros/imu/data_raw
```

If the custom publisher is running:

```bash
ros2 topic hz /sensor/imu
```

**Purpose:** Estimate the observed publication frequency from message arrival intervals.

The historical RAW_IMU result is approximately 49.94 Hz. The camera rates depend on the active stream configuration and should be measured rather than hard-coded into this baseline.

`ros2 topic hz` measures observed ROS message arrival intervals at the subscriber. It is not a measurement of sensor exposure timing or hardware synchronization.

### 8.6 Inspect the IMU topic's frame and fields

```bash
ros2 topic echo /uas1/mavros/imu/data_raw --once
```

Inspect these fields in the returned message:

```yaml
header:
  stamp:
  frame_id:
orientation:
angular_velocity:
linear_acceleration:
orientation_covariance:
angular_velocity_covariance:
linear_acceleration_covariance:
```

**Purpose:** Record what the live message actually contains. Do not infer the physical axis convention from the frame name alone.

### 8.7 Inspect package and launch configuration

The SM-A source review covered:

- `package.xml`
- `setup.py`
- `sensor_management.launch.py`
- `sensor_health_monitor.py`

To inspect these files on the machine, first change to the actual package source directory. The exact package source path was not specified in the core SM-A record, so do not assume one.

Example shell inspection commands after navigating to the package directory:

```bash
pwd
find . -maxdepth 3 -type f
sed -n '1,240p' package.xml
sed -n '1,260p' setup.py
sed -n '1,300p' launch/sensor_management.launch.py
```

**Purpose:**

- `pwd`: confirm which directory is being inspected.
- `find`: list package files and locate launch/source/configuration files.
- `sed`: read package dependencies, executable entry points and launch actions.

To search for declared topic names and publishers/subscribers:

```bash
grep -RInE 'camera/camera|mavros/imu|sensor/imu|create_publisher|create_subscription' .
```

**Purpose:** Locate the source-code declarations and call sites relevant to the acquisition interfaces. A grep result is source evidence, not runtime evidence.

### 8.8 Inspect the health interface only as a dependency

The historical SM-A source review identified:

- Topic: `/sensor_management/health`
- Type: `std_msgs/msg/String`
- Payload: JSON string

A read-only inspection command is:

```bash
ros2 topic info /sensor_management/health
ros2 topic echo /sensor_management/health --once
```

**Ownership:** Health monitoring logic, stale-data detection, rate monitoring, timestamp-regression checks, fault handling and recovery qualification belong to SM-D. This section records the interface dependency only.

### 8.9 Historical MAVROS telemetry checks

The SM03 verification record listed the following as the next diagnostic checks for additional MAVROS state telemetry:

```bash
ros2 topic echo /uas1/mavros/local_position/pose --once
ros2 topic echo /uas1/mavros/local_position/odom --once
ros2 topic echo /uas1/mavros/vfr_hud --once
```

**Purpose:** Determine whether these MAVROS telemetry topics deliver a message. These were recorded as proposed next checks in the SM03 note; do not report them as completed tests unless their outputs are available.

---

## 9. ROS 2 package and launch relationships

The SM-A source review inspected `package.xml`, `setup.py` and `sensor_management.launch.py`.

The recorded launch relationship is:

- `sensor_management.launch.py` starts the Strix IMU publisher.
- The same launch file starts the sensor health monitor.
- The RealSense driver is started separately.
- The direct MAVLink CSV logger is a separate path and must not be treated as proof of ROS 2 publication.

The exact package name, source directory, executable entry-point strings, and complete launch command are not included in the core SM-A source record. They are intentionally not fabricated here.

### 9.1 What to verify in `setup.py`

- Package name.
- Console-script entry points.
- Executable name mapped to `strix_imu_publisher`.
- Whether launch and configuration files are installed.

### 9.2 What to verify in `package.xml`

- ROS 2 package dependencies.
- Runtime dependencies required by the publisher and launch file.
- Dependencies required by the health monitor, noting that health-monitor ownership is SM-D.

### 9.3 What to verify in `sensor_management.launch.py`

- Which nodes are launched.
- Executable names and package references.
- Parameters and serial configuration, if present.
- Whether the RealSense driver is deliberately launched separately.

Do not infer runtime success from a launch-file declaration alone.

---

## 10. Timestamp, frame, unit and covariance provenance

| Property | Known from project evidence | Limitation |
|---|---|---|
| Camera message type | `sensor_msgs/msg/Image` | Exact `encoding`, `step`, `is_bigendian` and live `frame_id` must be read from a live message |
| Camera timestamp | Image messages contain a ROS header timestamp | Exact timestamp clock domain and exposure-time semantics belong to SM-B |
| MAVROS RAW_IMU type | `sensor_msgs/msg/Imu` | Validate live `header.stamp`, `frame_id`, units and covariance |
| Custom IMU timestamp | Processing-time ROS node clock in reviewed source | Does not preserve original MAVLink `time_usec` |
| Custom IMU frame | Default `strix_imu_link` in reviewed source | Does not prove physical mounting alignment |
| Acceleration conversion | `raw_accel * 9.80665 / 1000.0` | Depends on raw source unit assumption |
| Gyroscope conversion | `raw_gyro / 1000.0` | Depends on raw source unit assumption |
| Orientation | Not populated in reviewed custom publisher | Orientation must not be treated as available |
| Covariance | Custom publisher leaves angular-velocity and linear-acceleration covariance arrays at default zero | Zero is not a validated uncertainty estimate |
| Camera/IMU clock relationship | Not established by SM-A | SM-B responsibility |
| Physical sensor transforms | Not established by SM-A | SM-C responsibility |

---

## 11. Evidence classification and results

### 11.1 Established by the project records

- D455 and Strix R0.1 identified.
- Jetson Orin NX and ROS 2 Humble recorded as the baseline.
- RGB and Depth topic names and message types identified.
- Strix MAVLink `RAW_IMU` acquisition path inspected.
- Custom `/sensor/imu` publisher source inspected.
- MAVROS connection and RAW_IMU delivery verified in the separate SM03 verification record.
- RAW_IMU rate reported at approximately 49.94 Hz.
- Package and launch source files inspected.
- RealSense driver is started separately from the sensor-management launch.
- Direct MAVLink CSV logging and ROS 2 publication are distinct paths.

### 11.2 Not established by the core SM-A evidence

- Integrated, simultaneous runtime delivery of RGB, Depth and IMU through one complete acquisition session.
- Runtime delivery of custom `/sensor/imu`.
- Operational delivery of `/uas1/mavros/imu/data` (previously reported silent).
- Exact image encodings and all live camera header fields.
- Complete live QoS configuration for each interface.
- Correct physical IMU axes and sensor-to-body transforms.
- Camera–IMU clock mapping or physical temporal alignment.
- Validated IMU covariance/noise parameters.

Later camera integration records report D455 RGB/Depth acquisition and aligned Depth operation. Those later results are useful corroborating evidence but do not change the limits of the original SM-A source record or prove integrated camera-plus-IMU delivery.

---

## 12. SM-A closure checklist

- [x] Sensor identities and hardware/software baseline documented.
- [x] RGB and Depth topic names and message types documented.
- [x] Strix MAVLink RAW_IMU path documented.
- [x] Custom IMU publisher interface and source-level behavior documented.
- [x] Direct CSV logger distinguished from ROS 2 publishing.
- [x] Package and launch configuration review documented.
- [x] Known timestamp, frame, unit and covariance caveats recorded.
- [x] SM-B, SM-C, SM-D and SM-E ownership boundaries preserved.
- [x] Unverified interfaces and runtime limitations explicitly recorded.
- [ ] Integrated three-stream runtime acceptance — not claimed by this document.

**Closure interpretation:** SM-A Version 1.0 establishes the acquisition/interface documentation baseline. The checked items represent documented work and evidence classification; they do not imply that every sensor stream has passed integrated runtime acceptance.

---

## 13. Final disposition

**SM-A Version 1.0 — Acquisition & Interface Documentation Baseline Established.**

The acquisition interfaces, source paths, package/launch relationships and known data-provenance limitations are documented. The report deliberately distinguishes source inspection, recorded runtime verification and unverified interfaces.

Do not reopen SM-A merely to perform timing, calibration or health-monitoring work. Route those activities to SM-B, SM-C and SM-D respectively. If new runtime evidence is collected for an SM-A interface, append it with the command, date, environment, output/log reference and verification result.

---

## 14. Source and evidence register

1. **`SM-A — Acquisition & Interface.txt`** — original SM-A work summary; hardware, RGB/Depth topics, custom IMU publisher, package/launch review and acquisition-path caveats.
2. **`Develop Sensor Layer (1).txt`** — revised SM-A scope, interface inventory, evidence classification and closure criteria.
3. **`SM03 IMU Verification.txt`** — Jetson/ROS 2/MAVROS verification, RAW_IMU delivery and approximately 49.94 Hz result; processed IMU topic previously silent.
4. **`SM-D Sensor Health & Data Integrity.txt`** — ownership correction: SM-D owns health-monitor implementation and qualification.
5. **`Generate EOD Report.txt`** — later camera integration handover containing the RealSense launch command and additional camera-interface observations.

### Documentation rule

For future evidence additions, record:

- Date and machine/platform.
- ROS 2 distribution and sourced workspace.
- Exact command executed.
- Expected observation.
- Actual output or log filename.
- Result: `PASS`, `FAIL`, `PARTIAL` or `NOT RUN`.
- Any limitations or environmental conditions.

Never mark a test `PASS` solely because the command was issued; retain the observed output.