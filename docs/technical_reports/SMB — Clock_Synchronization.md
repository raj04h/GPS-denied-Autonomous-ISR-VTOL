# SM-B — Timing and Synchronization
## Consolidated Engineering Documentation and Evidence Record

**Document ID:** `SM-B.md`  
**Workstream:** SM-B — Timing and Synchronization  
**System:** Intel RealSense D455 + ZeroDrag Strix R0.1 IMU  
**Companion computer baseline:** NVIDIA Jetson Orin NX  
**Operating system / middleware:** Ubuntu / ROS 2 Humble  
**Evidence period:** 26 October 2026 sensor captures, with subsequent engineering evidence reviews  
**Document status:** Consolidated evidence record  
**Overall disposition:** Evidence review complete for the documented work packages; timing and physical synchronization acceptance remains conditional / not demonstrated where stated below.

---

# Document control

## Purpose

This document consolidates the three supplied SM-B engineering records into one project-level reference:

1. `smb.1.md` — SM-B.1, Camera and IMU Timestamp Provenance.
2. `smb.2.md` — SM-B.2, Timestamp Integrity and Data Continuity.
3. `smb.3.md` — B4.3 Clock-Domain Relationship and B4.4 Camera–IMU Temporal Relationship.

The consolidation preserves the technical findings, evidence scope, limitations, and acceptance distinctions in the source records. It does not create new test results or claim that unperformed commands or tests were executed.

## Scope and work-package mapping

The supplied records cover the following areas:

| Consolidated section | Source work package | Subject | Recorded disposition |
|---|---|---|---|
| 1 | SM-B.1 | Camera and IMU timestamp provenance | Completed with limitations |
| 2 | SM-B.2 | Timestamp integrity and data continuity | Analysis complete; conditional acceptance |
| 3 | B4.3 | Clock-domain relationship | Completed with limitations |
| 4 | B4.4 | Camera–IMU temporal relationship | Completed with limitations |
| 5 | Related evidence | RGB–Depth software association | Validated software association for the identified dataset; not physical synchronization |
| 6 | SM-B acceptance | Consolidated acceptance and open requirements | Conditional; physical synchronization not demonstrated |

**Scope boundary:** The supplied source records do not provide a complete detailed execution report for every possible SM-B hardware implementation activity. In particular, physical synchronization implementation, independent clock calibration, and hardware-level synchronization validation are not claimed as completed. Where an SM-B.6 or hardware synchronization activity is part of the wider project plan, its completion must be documented in a separate evidence record.

## Evidence and traceability rules

- Sensor/device timestamps, ROS header timestamps, host callback timestamps, host receive timestamps, and ROS publication timestamps are distinct evidence types.
- Separate capture sessions must not be presented as one simultaneous experiment.
- A monotonic timestamp sequence does not by itself prove continuity, accurate sampling, or synchronization.
- Host-arrival differences are not physical measurement-time offsets.
- RGB–Depth software pairing is not proof of hardware exposure synchronization or camera–IMU synchronization.
- Historical shell commands are reported only where the source records preserve them. Suggested inspection commands are labelled as such.
- Unresolved items remain open; they are not converted into completed results by consolidation.

---

# 1. SM-B.1 — Camera and IMU Timestamp Provenance

**Disposition:** Completed as a timestamp-source and software-provenance review, with unresolved semantics.

## 1.1 Objective

Identify the timestamp sources used by the Intel RealSense D455 RGB/Depth streams and ZeroDrag Strix R0.1 IMU path; document how timestamps enter ROS 2 and the capture logger; and distinguish sensor timestamps from host-observation and ROS-publication timestamps.

## 1.2 Recorded system baseline

| Item | Recorded configuration |
|---|---|
| Companion computer | NVIDIA Jetson Orin NX |
| OS / middleware | Ubuntu / ROS 2 Humble |
| Camera | Intel RealSense D455 |
| Camera serial | `235422301824` |
| Camera firmware | `5.17.0.9` |
| RealSense ROS driver | `realsense2_camera` 4.58.4 |
| librealsense | 2.58.4 |
| Flight controller | ZeroDrag Strix R0.1 |
| MCU | STM32H743 |
| RGB topic | `/camera/camera/color/image_raw` |
| Depth topic | `/camera/camera/depth/image_rect_raw` |
| Custom ROS IMU topic | `/sensor/imu` |
| ROS message types | `sensor_msgs/msg/Image`, `sensor_msgs/msg/Imu` |

This is the hardware baseline recorded by the SM-B.1 source document. It is retained here as the documented baseline, rather than inferred from other project conversations.

## 1.3 Timestamp terminology

| Timestamp type | Meaning | Project example |
|---|---|---|
| Sensor/device timestamp | Value supplied by sensor or device firmware | RealSense frame timestamp; Strix `RAW_IMU.time_usec` |
| ROS header timestamp | Timestamp carried in a ROS message header | `Image.header.stamp`; `Imu.header.stamp` |
| Host callback timestamp | Host clock sampled when camera callback is entered | `time.monotonic_ns()` |
| Host receive timestamp | Host clock sampled after MAVLink receive returns | `time.monotonic_ns()` after `recv_match()` |
| ROS publication timestamp | ROS clock sampled while constructing outgoing message | `self.get_clock().now().to_msg()` |
| Measurement time | Physical instant or interval represented by a measurement | Camera exposure/readout; IMU sampling instant/window |

These timestamps are not interchangeable. A timestamp can be monotonic without its relationship to physical measurement time being known. Host arrival times include transport, buffering, scheduling, and software execution delays.

## 1.4 RealSense D455 RGB timestamp provenance

**Identified path**

- Topic: `/camera/camera/color/image_raw`
- Type: `sensor_msgs/msg/Image`
- ROS timestamp field: `header.stamp`

The ROS image header exposes the timestamp consumed by downstream ROS nodes. The header alone does not reveal whether the driver populated it from a device clock, converted system time, or another configured source.

**SDK timestamp domains reviewed**

| Domain | General interpretation | Finding for historical capture |
|---|---|---|
| `HARDWARE_CLOCK` | Device hardware clock | Available SDK domain; not confirmed as active |
| `SYSTEM_TIME` | System-time-associated timestamp | Available SDK domain; not confirmed as active |
| `GLOBAL_TIME` | SDK-mapped system/global time domain | Available SDK domain; not confirmed as active |

Reviewing the SDK's possible domains does not establish which domain was active for a particular recorded frame. The retained evidence does not include a definitive per-frame domain record that closes this question.

**Host callback timestamp**

The concurrent capture/logger records host time at camera callback entry using:

```python
time.monotonic_ns()
```

The recorded field is:

```text
host_callback_monotonic_ns
```

It represents when the Jetson-side software entered the callback. It is not proven to be exposure start, exposure midpoint, exposure end, or a hardware trigger time.

**Established**

- RGB ROS topic and message type identified.
- `header.stamp` identified as the ROS timestamp field.
- Host callback timestamp mechanism identified.
- RealSense SDK timestamp-domain options reviewed.

**Not established**

- Active SDK timestamp domain for the historical frames.
- Whether ROS `header.stamp` preserves a camera-device timestamp or uses converted/system time.
- Exact timestamp semantics relative to exposure and frame readout.
- Validated mapping from D455 time to Jetson monotonic time.

## 1.5 RealSense D455 Depth timestamp provenance

**Identified path**

- Topic: `/camera/camera/depth/image_rect_raw`
- Type: `sensor_msgs/msg/Image`
- ROS timestamp field: `header.stamp`

The ROS header timestamp is identified, but the field itself does not disclose the underlying clock domain or exact physical measurement-time semantics.

The logger records host monotonic time at Depth callback entry in:

```text
host_callback_monotonic_ns
```

This is a Jetson software-observation timestamp, not proof of the physical depth measurement instant.

**Established**

- Depth ROS topic and message type identified.
- `header.stamp` identified.
- Host callback timing recorded separately.
- RealSense SDK timestamp-domain options reviewed.

**Not established**

- Active timestamp domain for historical Depth frames.
- Whether the ROS header retains device time or converted/system time.
- Exact depth measurement-time semantics.
- Calibrated relationship between Depth timestamps and Jetson monotonic time.

RGB–Depth software association is treated separately. Sharing a camera device/driver is not used as proof of physical RGB–Depth alignment.

## 1.6 Strix IMU / MAVLink `RAW_IMU` timestamp provenance

The reviewed Strix acquisition/logger path uses MAVLink `RAW_IMU`. The timestamp field is:

```text
RAW_IMU.time_usec
```

It is an unsigned 64-bit value in microseconds. The MAVLink message definition allows the value to represent either UNIX epoch time or time since system boot. That definition describes permitted interpretations; it does not identify which origin the Strix firmware actually uses.

**Logger sensor timestamp**

The direct MAVLink CSV logger records `RAW_IMU.time_usec` as:

```text
sensor_time_usec
```

The unit is microseconds. A value's magnitude may suggest a clock origin, but magnitude alone is not sufficient to confirm firmware semantics. The exact Strix timestamp origin and whether it denotes the physical IMU sampling instant remain unconfirmed.

**Host receive timestamp**

The logger separately records:

```text
host_receive_monotonic_ns
```

This is sampled using Jetson monotonic time after the MAVLink receive call (`recv_match()`) returns. It represents host-side message-reception observation, not the physical IMU sample time. It can include sensor/firmware scheduling, serialization, serial transport, buffering, OS scheduling, and application delay.

**Separate acquisition paths**

1. Direct MAVLink CSV logger: records `RAW_IMU.time_usec` and host receive timing.
2. Custom ROS 2 IMU publisher: receives MAVLink data and constructs `sensor_msgs/msg/Imu`.

A successful CSV capture does not, by itself, prove that the ROS 2 publisher emitted valid IMU messages in the same test.

**Established**

- `RAW_IMU` identified in the reviewed logger path.
- `RAW_IMU.time_usec` identified as the recorded sensor timestamp.
- Microsecond unit and two allowed MAVLink timestamp interpretations reviewed.
- `host_receive_monotonic_ns` identified as a separate host-observation timestamp.
- Sensor timestamp and host receive timestamp distinguished.

**Not established**

- Whether Strix firmware uses UNIX epoch or time since boot.
- Exact firmware implementation that assigns `time_usec`.
- Whether `time_usec` represents the physical sample instant, FIFO/batch time, firmware processing time, or another event.
- Sensor-to-host clock offset or drift.
- Receive/transport latency and its variability.

## 1.7 Jetson host clock provenance

The capture implementation uses:

```python
time.monotonic_ns()
```

Recorded fields include:

- `host_callback_monotonic_ns` — camera callback entry.
- `host_receive_monotonic_ns` — IMU message receive observation.

A monotonic clock is suitable for elapsed-time measurement on the host and is not intended to jump with wall-clock corrections. Its epoch is not a UNIX wall-clock epoch. It must not be directly compared with sensor timestamps unless a validated clock mapping exists.

The capture metadata also records a wall-clock capture-start string using an aware datetime. The metadata review found that the monotonic start and wall-clock start were sampled in consecutive calls, not as an atomic paired-clock measurement; the interval between calls was not recorded. The capture-end record retained a monotonic end timestamp without a corresponding wall-clock end sample.

This is a metadata limitation relevant to later clock-domain assessment. B.1 does not calculate or accept a clock offset.

## 1.8 ROS 2 timestamp assignment

**Camera messages**

The camera ROS messages are `sensor_msgs/msg/Image`; downstream nodes read the timestamp from:

```text
msg.header.stamp
```

The retained evidence identifies this as the ROS-visible camera timestamp but does not conclusively establish the underlying source/domain used for the historical capture.

**Custom ROS IMU publisher**

The reviewed publisher assigns the outgoing IMU message timestamp using:

```python
self.get_clock().now().to_msg()
```

The outgoing interface is:

- Topic: `/sensor/imu`
- Type: `sensor_msgs/msg/Imu`

Therefore, the ROS IMU `header.stamp` is generated from the publisher's ROS clock when the message is constructed. It is not a direct copy of `RAW_IMU.time_usec` in the reviewed implementation.

Implications:

- Preserve the original MAVLink timestamp separately if it is needed for later timing analysis.
- The ROS header represents publisher-side ROS-clock time, not automatically the FCU measurement time.
- The relationship between ROS time and Jetson monotonic time depends on the ROS clock configuration/runtime and was not established in B.1.
- The presence of a ROS timestamp does not prove that original sensor acquisition time has been preserved.

## 1.9 Consolidated timestamp provenance matrix

| Stream | Field | Source/mechanism | What it establishes | What it does not establish |
|---|---|---|---|---|
| RGB | `header.stamp` | ROS `Image` | Timestamp delivered to ROS consumers | Active device clock or exposure instant |
| Depth | `header.stamp` | ROS `Image` | Timestamp delivered to ROS consumers | Active device clock or depth measurement instant |
| RGB/Depth | `host_callback_monotonic_ns` | Jetson `time.monotonic_ns()` | Host callback observation | Physical acquisition instant |
| Strix IMU | `RAW_IMU.time_usec` / `sensor_time_usec` | MAVLink `RAW_IMU` | Timestamp value supplied in MAVLink | Exact clock origin or physical sample-time semantics |
| Strix IMU | `host_receive_monotonic_ns` | Jetson monotonic clock after receive | Host receive observation | Physical IMU sampling time |
| ROS IMU | `header.stamp` | `self.get_clock().now().to_msg()` | ROS clock at message construction | Original MAVLink timestamp or physical sample time |

## 1.10 Commands and inspection procedures

### Exact commands explicitly retained in project notes

The following exact command is explicitly preserved in the project record as the D455 driver-parameter inspection step:

```bash
ros2 param list /camera/camera
```

It was intended to inspect the active RealSense node parameters, including timestamp- and synchronization-related configuration. The command's presence does not prove that a particular parameter value or timestamp domain was confirmed.

The camera launch configuration preserved in project setup notes is:

```bash
source /opt/ros/humble/setup.bash

ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true \
  enable_depth:=true \
  align_depth.enable:=true
```

This launches RGB and Depth and enables depth-to-color alignment. It is included as acquisition context, not proof of timestamp-domain selection.

### Non-destructive ROS 2 inspection commands

The commands below are reproducible interface/header inspection commands. Unless a corresponding output was archived, this report does not claim that every command below was run during the historical B.1 review.

```bash
# List camera and IMU topics
ros2 topic list | grep -E 'camera|imu'

# Inspect RGB topic type and publisher information
ros2 topic info /camera/camera/color/image_raw -v

# Inspect one RGB message, including header.stamp
ros2 topic echo /camera/camera/color/image_raw --once

# Inspect Depth topic type and publisher information
ros2 topic info /camera/camera/depth/image_rect_raw -v

# Inspect one Depth message, including header.stamp
ros2 topic echo /camera/camera/depth/image_rect_raw --once

# Inspect custom IMU topic type and publisher information
ros2 topic info /sensor/imu -v

# Inspect one custom IMU message, including header.stamp
ros2 topic echo /sensor/imu --once

# Inspect RealSense node parameters
ros2 param list /camera/camera
```

### Source-code / definition review targets

| Component | Review target | Purpose |
|---|---|---|
| RealSense ROS driver / SDK | Frame timestamp and timestamp-domain handling | Identify camera timestamp-source candidates |
| Concurrent sensor logger | Camera callback timestamp capture | Identify host callback observation |
| Concurrent sensor logger | `RAW_IMU.time_usec` extraction | Identify Strix timestamp field |
| Concurrent sensor logger | `recv_match()` and `time.monotonic_ns()` | Identify host receive timestamp path |
| Custom MAVLink-to-ROS IMU publisher | `self.get_clock().now().to_msg()` | Identify ROS IMU header assignment |
| MAVLink common message definition | `RAW_IMU.time_usec` | Confirm units and allowed interpretations |

The exact historical shell invocation used to launch the direct MAVLink logger is not preserved in the source material reviewed for this report. No logger launch command is invented. Source-code inspection also does not prove live runtime delivery.

## 1.11 Completed versus not achieved

**Completed / established in B.1**

- [x] Identified D455 RGB ROS topic and message type.
- [x] Identified D455 Depth ROS topic and message type.
- [x] Identified `header.stamp` for both image streams.
- [x] Reviewed RealSense SDK timestamp domains: `HARDWARE_CLOCK`, `SYSTEM_TIME`, `GLOBAL_TIME`.
- [x] Identified host camera callback timestamp using `time.monotonic_ns()`.
- [x] Identified Strix `RAW_IMU.time_usec` as the logger's IMU sensor timestamp field.
- [x] Reviewed MAVLink microsecond unit and permitted epoch/boot-time interpretations.
- [x] Identified host IMU receive timestamp using Jetson monotonic time after receive.
- [x] Reviewed custom ROS IMU publisher assignment using `self.get_clock().now().to_msg()`.
- [x] Documented that the ROS IMU header timestamp is not a direct copy of `RAW_IMU.time_usec`.
- [x] Distinguished device, host-observation and ROS-publication timestamps.

**Not achieved / not proven by B.1**

- [ ] Active RealSense timestamp domain confirmed for historical capture.
- [ ] Exact D455 RGB exposure-time semantics confirmed.
- [ ] Exact D455 Depth measurement-time semantics confirmed.
- [ ] Strix firmware origin of `RAW_IMU.time_usec` confirmed.
- [ ] `time_usec` proven to represent the physical IMU sample instant.
- [ ] ROS clock mapped to Jetson monotonic time with measured uncertainty.
- [ ] D455 clock mapped to Jetson monotonic time.
- [ ] Strix clock mapped to Jetson monotonic time.
- [ ] Camera and IMU mapped to a validated common timebase.
- [ ] Camera–IMU temporal offset or drift calibrated.
- [ ] Physical camera–IMU synchronization demonstrated.

**B.1 final disposition:** Completed for timestamp-source/field identification and provenance documentation only. It is not a camera–IMU synchronization acceptance, clock-calibration acceptance, or VIO timing-readiness sign-off.

---

# 2. SM-B.2 — Timestamp Integrity and Data Continuity

**Document type:** Engineering evidence record  
**Evidence baseline:** Recorded sensor captures dated 26 October 2026  
**Status:** Analysis/evidence review completed; conditional acceptance

## 2.1 Objective

Assess the timestamp behaviour and data continuity visible in the available RGB, Depth and Strix IMU records.

The review addresses:

- Whether recorded timestamps progress monotonically.
- Whether duplicate or regressing timestamps were reported.
- The distribution of intervals between successive samples.
- Observed sampling behaviour compared with requested/configured rates.
- Large intervals and discontinuities in the recorded sequences.
- The distinction between sensor-reported timestamps and host-arrival timestamps.

**Scope boundary:** This is a timestamp-integrity and data-continuity evidence review. It is not proof of physical camera–IMU synchronization, calibrated clock offset/drift, or flight/navigation performance.

## 2.2 Hardware and data context

| Stream | Recorded source / field | Host-side field |
|---|---|---|
| RGB | Camera/ROS header timestamp (`header_stamp_ns`) | `host_callback_monotonic_ns` |
| Depth | Camera/ROS header timestamp (`header_stamp_ns`) | `host_callback_monotonic_ns` |
| IMU | MAVLink `RAW_IMU.time_usec`, recorded as `sensor_time_usec` | `host_receive_monotonic_ns` |

The records distinguish camera and IMU sensor timestamp fields from host monotonic timestamps. The timestamp fields must not be assumed to share a clock domain merely because they are stored in the same dataset.

The exact timestamp semantics remain qualified by the provenance limitations documented in SM-B.1.

## 2.3 Evidence reviewed

### Concurrent capture dataset

**Dataset directory**

```text
~/Autonomous-ISR-VTOL/data/concurrent_sensor_captures/20261026_212010/
```

**Recorded files**

```text
session_metadata.json
rgb_timing.csv
depth_timing.csv
imu.csv
sm02b_association_10ms/matched_pairs.csv
sm02b_association_10ms/unmatched_frames.csv
sm02b_association_10ms/summary.json
```

The session metadata records:

- Capture start: `2026-10-26T21:20:10.179104+05:30`
- Requested capture duration: 60 seconds
- Recorded elapsed duration: 60.265967 seconds
- Host clock: `time.monotonic_ns`
- RGB records: 836
- Depth records: 865
- RAW_IMU records: 3,007
- Requested RAW_IMU rate: 50 Hz

The metadata states that camera header timestamps were preserved as reported. It also states that camera host timestamps were sampled at ROS callback entry and the IMU host timestamp was sampled after the MAVLink `RAW_IMU` message was returned by pymavlink.

**Important metadata limitation:** The capture is a concurrent host-arrival logging record. Its metadata explicitly does not establish hardware exposure synchronization or a calibrated relationship between sensor clock domains.

### Historical captures

The review also considered separate historical camera and IMU captures:

| Stream | Capture ID | Requested rate / context |
|---|---|---|
| RGB and Depth | `20261026_203917` | Camera requested at 30 Hz |
| RGB and Depth | `20261026_211906` | Camera requested at 30 Hz |
| Strix IMU | `20261026_203459` | IMU timing capture |
| Strix IMU | `20261026_211803` | IMU timing capture |

These are separate capture sessions. Their results are reported independently and must not be treated as one simultaneous multi-sensor experiment.

## 2.4 Results — concurrent dataset `20261026_212010`

The following figures are the recorded timing-analysis results for this dataset. Interval statistics are reported separately for sensor/header timestamps and host-arrival timestamps.

### RGB

| Metric | Header timestamp | Host callback timestamp |
|---|---:|---:|
| Samples | 836 | 836 |
| Time span | 60.048716 s | — |
| Median interval | 66.721 ms | 66.731 ms |
| Mean interval | 71.915 ms | 71.915 ms |
| P95 interval | 133.438 ms | 133.171 ms |
| Minimum interval | 66.710 ms | 65.032 ms |
| Maximum interval | 333.607 ms | 333.710 ms |
| Median-derived rate | 14.9877 Hz | 14.9855 Hz |
| Timestamp regressions | 0 reported | — |
| Duplicate timestamps | 0 reported | — |

**Finding:** The RGB timestamp sequence was reported as monotonic with no duplicates. The interval distribution nevertheless contains long intervals, with a maximum interval of approximately 333.6 ms. The observed median-derived rate is approximately 15 Hz, not the requested 30 Hz used in other camera capture sessions.

### Depth

| Metric | Header timestamp | Host callback timestamp |
|---|---:|---:|
| Samples | 865 | 865 |
| Time span | 59.981996 s | — |
| Median interval | 66.721 ms | 66.737 ms |
| Mean interval | 69.424 ms | 69.423 ms |
| P95 interval | 66.735 ms | 67.796 ms |
| Minimum interval | 66.710 ms | 65.186 ms |
| Maximum interval | 333.566 ms | 333.689 ms |
| Median-derived rate | 14.9877 Hz | 14.9843 Hz |
| Timestamp regressions | 0 reported | — |
| Duplicate timestamps | 0 reported | — |

**Finding:** The Depth timestamp sequence was reported as monotonic with no duplicates. Its median interval is consistent with approximately 15 Hz, but the maximum interval is approximately 333.6 ms. Monotonic progression alone is not sufficient to establish uninterrupted or rate-compliant delivery.

### Strix IMU

| Metric | Sensor timestamp (`sensor_time_usec`) | Host receive timestamp |
|---|---:|---:|
| Samples | 3,007 | 3,007 |
| Time span | 60.119942 s | 60.085710 s |
| Median interval | 20.003 ms | 19.981 ms |
| Mean interval | 20.000 ms | 19.989 ms |
| P95 interval | 20.313 ms | 21.593 ms |
| Minimum interval | 19.273 ms | 0.227 ms |
| Maximum interval | 20.713 ms | 25.020 ms |
| Median-derived rate | 49.9925 Hz | 50.0464 Hz |
| Timestamp regressions | 0 reported | — |
| Duplicate timestamps | 0 reported | — |

**Finding:** In this concurrent dataset, the IMU sensor timestamps show a regular interval distribution around 20 ms, corresponding to approximately 50 Hz. The host receive intervals are also approximately 50 Hz, although their minimum and P95 values show arrival-time variation.

### Sensor timestamp versus host timestamp difference

For the IMU, the recorded difference:

```text
host_receive_monotonic_ns / 1000 - sensor_time_usec
```

was reported as:

| Statistic | Difference |
|---|---:|
| Median | 4,508,785.328 µs |
| Minimum | 4,471,767.336 µs |
| Maximum | 4,579,185.536 µs |
| P95 | 4,541,504.977 µs |
| Full range | 107,418.2 µs |

**Interpretation limitation:** This arithmetic difference is not a validated clock offset. The two timestamp fields may represent different clock domains and different event semantics; the observed difference may include clock-origin differences, drift and receive latency. No calibrated offset or drift result is claimed from it.

## 2.5 Historical timing observations

These results are from separate capture sessions and are retained as historical evidence. They are not merged with the concurrent dataset statistics above.

### RealSense camera captures

| Capture | Requested rate | RGB observed rate | Depth observed rate | Maximum RGB interval | Maximum Depth interval |
|---|---:|---:|---:|---:|---:|
| `20261026_203917` | 30 Hz | 29.32 Hz | 29.337 Hz | 200.086 ms | 166.741 ms |
| `20261026_211906` | 30 Hz | 14.988 Hz | 14.988 Hz | 533.761 ms | 266.877 ms |

Additional recorded observations:

- Both camera captures were reported as monotonic.
- Long intervals were identified in both sessions.
- The observed camera rate differed materially between the two captures despite the same requested rate.
- The reason for the approximately 15 Hz result in `20261026_211906` was not established.

### Strix IMU captures

| Capture | Samples | Median sensor interval | Maximum sensor interval | Intervals over 100 ms | Intervals over 500 ms |
|---|---:|---:|---:|---:|---:|
| `20261026_203459` | 3,107 | 20.002 ms | 4,360,320.105 ms | 1 | 1 |
| `20261026_211803` | 3,109 | 19.997 ms | 4,810,717.405 ms | 7 | 1 |

Additional recorded observations:

- Sensor timestamps were reported as monotonic.
- Very large positive sensor timestamp discontinuities were identified.
- Host arrival intervals were substantially more regular than the sensor timestamp intervals in these historical captures.
- The causes of the large sensor timestamp intervals were not established.

**Key engineering finding:** A monotonic timestamp sequence can still contain very large discontinuities. Monotonicity alone does not prove continuity, sampling consistency or acceptable timing performance.

## 2.6 RGB–Depth association result — related evidence, separate claim

The concurrent dataset includes an RGB–Depth software association result using a 10 ms tolerance.

| Result | Count / value |
|---|---:|
| Accepted pairs | 821 |
| Unmatched RGB frames | 15 |
| Unmatched Depth frames | 44 |
| Median absolute header timestamp difference | 0.065186 ms |
| P95 absolute header timestamp difference | 0.066162 ms |
| Maximum absolute header timestamp difference | 0.066163 ms |
| Configured association tolerance | 10 ms |

The association output files are present:

- `sm02b_association_10ms/matched_pairs.csv`
- `sm02b_association_10ms/unmatched_frames.csv`
- `sm02b_association_10ms/summary.json`

**Disposition:** The project records report the software pairing, pair accounting, timestamp monotonicity, arithmetic and tolerance checks as validated for this dataset.

**Strict limitation:** This result demonstrates software association of recorded header timestamps. It does not establish common hardware exposure timing, physical RGB–Depth synchronization, or camera–IMU synchronization. It must not be used to overstate the SM-B.2 result.

## 2.7 What was completed

| Activity | Evidence-based status |
|---|---|
| Identify RGB, Depth and IMU timestamp fields | Completed |
| Distinguish sensor/header timestamps from host-arrival timestamps | Completed |
| Review timestamp progression and monotonicity findings | Completed for the recorded captures |
| Review duplicate/regression findings | Completed for the reported datasets; zero reported in `20261026_212010` |
| Review interval distributions and observed rates | Completed for the listed captures |
| Identify long intervals and timestamp discontinuities | Completed |
| Compare sensor timestamp behaviour with host-arrival behaviour | Completed as an observational comparison |
| Preserve the concurrent dataset and its association outputs | Recorded as available |
| Document unresolved causes and clock-domain limitations | Completed |

## 2.8 What was not achieved

The following items are not established by the evidence reviewed:

1. **Root cause of camera rate variation:** The difference between approximately 29.3 Hz and approximately 15 Hz across separate camera captures has not been explained.
2. **Root cause of historical IMU discontinuities:** The very large positive sensor timestamp intervals in the historical IMU captures remain unexplained.
3. **Formal timing tolerance acceptance:** Application-specific maximum allowable jitter, data gaps, latency and timestamp error thresholds are not established in the reviewed evidence.
4. **Calibrated clock offset:** No validated mapping between the camera, Strix and Jetson clock domains is demonstrated by this analysis.
5. **Calibrated clock drift:** No accepted relative clock-drift estimate is established.
6. **Physical camera–IMU synchronization:** No physical measurement-time alignment result is demonstrated by SM-B.2.
7. **Guaranteed 30 Hz camera operation:** The records do not demonstrate consistent 30 Hz RGB and Depth output across the reviewed captures.
8. **Long-duration qualification:** The available captures do not establish long-duration timing reliability beyond the recorded sessions.
9. **Flight/system-level continuity:** This work does not establish estimator continuity, navigation performance, or system-level fault tolerance.

These are open findings or separate verification requirements. They must not be marked complete based on timestamp analysis alone.

## 2.9 Commands and execution traceability

The available records preserve:

- Dataset directory and filenames.
- Session metadata and sample counts.
- Reported interval and rate statistics.
- Association output filenames and summary counts.
- Timestamp field names and the stated host timestamp capture points.

The source records reviewed for this document do not contain a complete, attributable terminal-command transcript for the SM-B.2 timestamp analysis. They do not reliably identify every command, script invocation, shell session, script revision or exact command-line argument used to produce each statistic.

For that reason, this report deliberately does not list reconstructed shell commands as if they were executed during the original work. Doing so would create false execution history.

The following command is documented in a later SM-B.4 planning record for locating existing requirements and reference files. It is not an SM-B.2 analysis command and must not be represented as one:

```bash
cd ~/Autonomous-ISR-VTOL

echo "===== B4.5 EXISTING REQUIREMENTS / REFERENCES ====="

find . -type f \
  \( -iname "*.md" -o -iname "*.txt" -o -iname "*.yaml" -o -iname "*.yml" -o -iname "*.json" \) \
  -not -path "./.git/*" \
  | grep -Ei 'sync|timing|sensor|camera|imu|acceptance|requirement|SM-B'
```

**Traceability action:** If the original terminal history, shell transcript, analysis script or saved notebook is available, attach it to this record as a separate execution log. Until then, retain the measurements as documented project evidence, but do not claim that this file contains a complete command-by-command reproduction record.

## 2.10 Acceptance assessment

| Requirement area | Assessment | Reason |
|---|---|---|
| Timestamp field identification | COMPLETED | Relevant camera, IMU and host timestamp fields are documented |
| Timestamp monotonicity review | COMPLETED WITH LIMITATIONS | Monotonicity findings are recorded; this does not establish continuity |
| Duplicate/regression review | COMPLETED WITH LIMITATIONS | Zero reported in the concurrent dataset; retain scope of each capture |
| Sampling interval characterization | COMPLETED WITH LIMITATIONS | Interval distributions and rates are documented |
| Data continuity assessment | CONDITIONAL | Long intervals and historical discontinuities remain unexplained |
| Host-arrival comparison | COMPLETED AS OBSERVATION | Host timestamps were compared; this is not clock calibration |
| Timing threshold acceptance | NOT DEMONSTRATED | Application-specific acceptance limits are not established |
| Physical camera–IMU synchronization | NOT DEMONSTRATED | Outside what this timestamp-integrity evidence proves |

**Final SM-B.2 disposition**

- Analysis/evidence review: **COMPLETED**
- Timestamp-integrity acceptance: **CONDITIONAL**
- Anomaly root-cause investigation: **OPEN**
- Physical camera–IMU synchronization: **NOT DEMONSTRATED by SM-B.2**

SM-B.2 can be closed as an evidence-review milestone only if the open anomalies and limitations remain in the project findings register. It must not be recorded as a full timing-performance pass.

---

# 3. B4.3 — Clock-Domain Relationship

**Disposition:** Completed with limitations.

## 3.1 Objective

B4.3 assessed whether the available D455, Strix IMU and host timestamp records supported a defensible relationship between their clocks.

The assessment covered:

1. Reviewing timestamp provenance established in B4.1 and B4.2.
2. Comparing camera sensor/header timestamps with camera host callback timestamps.
3. Comparing Strix `RAW_IMU.time_usec` with host IMU receive timestamps.
4. Reviewing timestamp interval distributions, monotonicity and discontinuities.
5. Assessing whether an apparent offset could be interpreted as a clock offset.
6. Assessing whether relative clock drift could be estimated.
7. Recording uncertainty and unresolved assumptions.

## 3.2 Clock-domain model

A clock-domain relationship can be represented by an affine mapping:

\[
t_J = a\,t_S + b
\]

where:

- \(t_S\) is a timestamp expressed in a sensor clock domain.
- \(t_J\) is the corresponding timestamp expressed in the host reference domain.
- \(a\) represents the relative clock-rate relationship.
- \(b\) represents the clock offset.

If the clocks have the same rate, \(a\) may be close to one. If their rates differ, a fixed offset alone is insufficient to describe their relationship.

This model is only meaningful when the paired timestamps refer to comparable events and the timestamp origins, units and event semantics are understood. Transport delay, buffering, driver processing and callback scheduling must also be accounted for when using host observations.

## 3.3 Camera-to-host comparison

The investigation compared available D455 camera timestamp fields with host callback monotonic timestamps.

The comparison was useful for examining:

- Timestamp progression within the camera stream.
- Differences between the camera timestamp record and host callback observation.
- Timing behaviour and discontinuities in the recorded stream.

However, the historical active SDK timestamp domain and exact physical exposure-time semantics were not confirmed. Therefore, the comparison did not establish a calibrated camera-to-host clock mapping.

## 3.4 IMU-to-host comparison

The investigation compared MAVLink `RAW_IMU.time_usec` with `host_receive_monotonic_ns`.

The review considered:

- Sensor timestamp progression.
- Host receive-time progression.
- Possible timestamp-origin interpretations.
- Interval distributions and discontinuities.
- The distinction between the MAVLink sensor timestamp and the host receive timestamp.
- The separate ROS publication timestamp path.

The exact Strix timestamp origin and measurement-time semantics remained unresolved. A difference between `RAW_IMU.time_usec` and host monotonic time therefore cannot be treated as a calibrated sensor-to-host offset.

## 3.5 Offset assessment

For two clocks, a clock offset is meaningful only when the two timestamps refer to the same physical instant or to events whose timing relationship is independently known.

A simple subtraction,

\[
\Delta t = t_A - t_B,
\]

does not establish a calibrated offset if:

- the clock origins are different or unknown;
- one timestamp is a sensor timestamp and the other is a host arrival timestamp;
- the timestamps refer to different physical events;
- transport and buffering delays are unknown; or
- the timestamp domains have not been mapped.

The available B4.3 records did not satisfy the evidence requirements for a calibrated D455-to-host mapping, a calibrated Strix-to-host mapping, or a relative camera-to-IMU clock offset.

## 3.6 Drift assessment

Clock drift concerns the relative rates of two clocks over time. It cannot be reliably established from a single timestamp difference or from arrival-time variation alone.

The investigation reviewed timestamp intervals and discontinuities. The available records were not sufficient to separate true clock-rate difference from:

- timestamp-origin or timestamp-semantics uncertainty;
- message transport delay;
- buffering;
- host scheduling and callback latency;
- timestamp discontinuities; and
- differences between measurement-time and arrival-time observations.

No defensible calibrated relative clock drift was established.

## 3.7 Historical timing observations

The consolidated SM-B evidence contains the following historical observations. They are evidence of recorded stream behaviour, not proof of synchronization or final acceptance.

### RealSense D455

| Capture | Requested rate | RGB observed rate | Depth observed rate |
|---|---:|---:|---:|
| `20261026_203917` | 30 Hz | 29.32 Hz | 29.337 Hz |
| `20261026_211906` | 30 Hz | 14.988 Hz | 14.988 Hz |

Both camera streams were reported as monotonic in the reviewed evidence. Long intervals were identified. The approximately 15 Hz result in capture `20261026_211906` was not explained in the available record.

### Strix IMU

| Capture | Samples | Median sensor interval | Maximum sensor interval |
|---|---:|---:|---:|
| `20261026_203459` | 3,107 | 20.002 ms | 4,360,320.105 ms |
| `20261026_211803` | 3,109 | 19.997 ms | 4,810,717.405 ms |

The reviewed records reported monotonic sensor timestamps but also very large positive timestamp intervals. The cause of these discontinuities was not established. Host-arrival intervals were reported as substantially more regular.

**Engineering interpretation:** Monotonicity alone does not prove continuous, accurate or calibrated sensor timing. Large timestamp gaps require explanation before the stream can be treated as a reliable timing reference.

## 3.8 B4.3 findings

**Established**

- Camera sensor/header timestamps and host callback timestamps were identified and compared.
- Strix sensor timestamps and host receive timestamps were identified and compared.
- Timestamp interval distributions, monotonicity and discontinuities were reviewed.
- Clock-domain uncertainty was documented.
- The distinction between a numerical timestamp difference and a calibrated clock offset was documented.
- The limitations of estimating clock drift from the available evidence were documented.

**Not established**

- A calibrated camera-to-host clock mapping.
- A calibrated Strix-to-host clock mapping.
- A calibrated relative camera-to-IMU clock offset.
- Relative clock drift.
- Physical camera–IMU synchronization.

**B4.3 disposition: COMPLETED WITH LIMITATIONS.**

---

# 4. B4.4 — Camera–IMU Temporal Relationship

**Disposition:** Completed with limitations.

## 4.1 Objective

B4.4 assessed whether the available camera and IMU records could establish a defensible temporal relationship between their physical measurements.

The investigation reused the B4.1–B4.3 findings and the existing October 26 dataset. It did not repeat RGB–Depth software association analysis.

The activities recorded as complete were:

1. Camera–IMU evidence inventory.
2. Review of camera and IMU measurement-time semantics.
3. Comparison of camera callback and IMU receive timestamps.
4. Review of existing camera–IMU temporal relationship evidence.
5. Assessment of temporal-calibration applicability.
6. Review of available camera and IMU frame/transform evidence.
7. Documentation of offline temporal-calibration limitations.
8. Preparation of the calibration applicability and limitations record.
9. Preparation of the final camera–IMU temporal relationship record.

## 4.2 Measurement time versus host-arrival time

The central B4.4 distinction is between the time a sensor makes a measurement and the time the host software observes the corresponding data.

A simplified camera data path is:

1. Image exposure and acquisition.
2. Camera/SDK timestamp assignment.
3. Driver and software processing.
4. Frame delivery to the host callback.
5. Host callback timestamp observation.

A simplified IMU data path is:

1. IMU sampling.
2. Firmware/MAVLink timestamping and message formation.
3. Message transport.
4. Host message reception.
5. Host receive timestamp observation and subsequent ROS publication.

The camera callback timestamp and IMU receive timestamp describe host-side observations. They do not necessarily identify the original physical measurement instants.

Consequently, the difference between a camera callback time and an IMU receive time includes the effects of the separate acquisition, processing, transport, buffering and scheduling paths. It must not be interpreted directly as a physical camera–IMU measurement-time offset.

## 4.3 Host-arrival comparison

The consolidated B4.4 record reports the following October 26 host-arrival comparison:

| Comparison | Median absolute arrival difference | P95 |
|---|---:|---:|
| RGB callback – IMU receive | 4.723 ms | 9.572 ms |
| Depth callback – IMU receive | 5.062 ms | 9.570 ms |

These statistics characterize the observed differences between the recorded host-side timestamps.

The P95 is a percentile of the observed absolute arrival-time differences in the analyzed data. It is not a physical synchronization tolerance and does not mean that 95% of camera exposures and IMU samples were physically aligned within that interval.

**Interpretation:** The dataset supports a characterization of the software-observed host-arrival relationship. It does not establish the physical time difference between camera exposure and IMU sampling.

## 4.4 Temporal calibration applicability

Temporal calibration attempts to estimate the time relationship between camera and IMU measurements.

A simplified fixed-offset model is:

\[
t_{\mathrm{IMU}} = t_{\mathrm{camera}} + \Delta t
\]

where \(\Delta t\) is the temporal offset, provided the clock-rate relationship is already understood and a constant-offset model is appropriate.

If relative clock-rate difference is relevant, a more general model is:

\[
t_{\mathrm{IMU}} = a\,t_{\mathrm{camera}} + b
\]

where \(a\) represents relative clock rate and \(b\) represents offset.

A defensible calibration requires timestamp semantics that identify comparable measurement events, suitable data, a method whose assumptions match the hardware configuration, and validation of the estimated relationship. Depending on the method, useful evidence may include sufficiently informative visual observations and inertial measurements over a suitable motion sequence.

The historical dataset and host-arrival records did not provide sufficient evidence to establish a validated physical camera–IMU temporal calibration. No calibrated physical offset should be inferred from the host-arrival statistics.

An online visual–inertial temporal-offset estimation approach was considered as a possible technical reference. It was not adopted as a validated solution for this D455-plus-separate-Strix configuration. The existence of an estimator capable of estimating an offset does not, by itself, prove that the underlying sensor timestamps have correct measurement-time semantics.

## 4.5 Frame and transform evidence

B4.4 also reviewed available camera/IMU frame and transform evidence because temporal and spatial calibration are distinct but both matter to an integrated camera–IMU system.

Temporal calibration concerns **when** measurements occurred relative to one another.

Spatial or extrinsic calibration concerns **where** the sensor coordinate frames are positioned and **how** they are oriented relative to one another.

A rigid transform can be represented as:

\[
T =
\begin{bmatrix}
R & t\\
0 & 1
\end{bmatrix}
\]

where \(R\) is a rotation matrix and \(t\) is a translation vector.

Reviewing frame names or available transforms does not prove that the physical camera-to-IMU extrinsic transform has been measured and validated. The B4.4 record documents a review of available frame and transform evidence; it does not claim completion of physical camera–IMU extrinsic calibration.

## 4.6 Why the existing data was insufficient for offline temporal calibration

The evidence limitations carried into B4.4 include:

- The active historical D455 timestamp domain was not fully established.
- Exact camera exposure-time semantics were not established.
- The definitive Strix firmware timestamp origin and measurement-time semantics were not established.
- The camera-to-host and Strix-to-host clock mappings were not calibrated.
- The host callback and receive timestamps represent software observation/arrival events, not necessarily sensor measurement events.
- Transport, buffering and scheduling contributions were not independently separated from measurement timing.
- The available records did not demonstrate a validated camera–IMU temporal offset.
- Available frame/transform evidence did not establish a validated physical camera–IMU extrinsic transform.

These limitations prevent a reliable physical temporal calibration claim from being made from the existing offline evidence.

## 4.7 B4.4 findings

**Established**

- The available camera–IMU timing evidence was inventoried.
- Camera and IMU measurement-time semantics were reviewed, with unresolved items explicitly retained.
- Host callback and IMU receive timestamps were compared.
- The observed host-arrival relationship was characterized.
- Temporal-calibration applicability was assessed.
- Available frame and transform evidence was reviewed.
- Offline temporal-calibration limitations were documented.
- The camera–IMU temporal relationship record and calibration applicability/limitations record were prepared.

**Not established**

- Physical camera–IMU measurement-time offset.
- Validated camera–IMU temporal calibration.
- Validated camera-to-IMU clock mapping.
- Physical camera–IMU hardware synchronization.
- Validated physical camera–IMU extrinsic calibration.

**B4.4 disposition: COMPLETED WITH LIMITATIONS.**

---

# 5. Combined technical interpretation

## 5.1 B4.3 versus B4.4

| Question | B4.3 answer | B4.4 consequence |
|---|---|---|
| Are timestamp sources and clock domains distinguishable? | Their fields and software paths were reviewed, but some clock semantics remain unresolved. | Measurement-time correspondence cannot be assumed. |
| Is a calibrated clock mapping available? | No calibrated camera-to-host or Strix-to-host mapping was established. | A physical camera–IMU offset cannot be derived from the current evidence. |
| Do host timestamps show a relationship? | Host-side timestamp behaviour was examined. | Host-arrival differences can be characterized, but they are not physical measurement-time offsets. |
| Is clock drift known? | No defensible relative drift was established. | A fixed temporal offset cannot be assumed to remain valid over time. |
| Is physical synchronization demonstrated? | No. | No physical camera–IMU synchronization claim is supported. |

## 5.2 Evidence hierarchy

| Evidence type | What it can support | What it cannot establish by itself |
|---|---|---|
| Sensor timestamp progression | Within-stream timestamp behaviour | Correct physical measurement-time semantics |
| Host callback/receive timestamps | Host-observed arrival behaviour | Sensor acquisition-time offset |
| RGB–Depth software pairing | Software timestamp association between RGB and Depth | Camera–IMU hardware synchronization |
| Clock mapping | Relationship between clock readings, if properly calibrated | Correctness of sensor event semantics unless independently established |
| Temporal calibration | Estimated camera–IMU measurement-time relationship, subject to method and validation | Hardware-trigger synchronization unless that is what was implemented and tested |
| Hardware synchronization test | Physical synchronization performance under the tested configuration | Performance outside the tested configuration and conditions |

## 5.3 Engineering interpretation

Before timestamps from different streams can be compared, the engineering record must establish:

1. Which clock generated each timestamp.
2. Its epoch and unit.
3. The event represented by the timestamp.
4. Any driver/firmware clock conversion.
5. Delay between physical measurement and software observation.
6. Uncertainty in any mapping between clocks.

The camera header stamp, camera callback time, MAVLink `time_usec`, host IMU receive time and ROS IMU header stamp may all be valid values while still representing different clocks and events.

**No synchronization claim is made.** Host callback/receive timestamps characterize software observation. ROS publication time is not automatically sensor measurement time. A monotonic host clock does not automatically synchronize independent device clocks.

---

# 6. Consolidated historical data and related observations

This section keeps separate datasets and analysis scopes distinct.

## 6.1 Concurrent dataset `20261026_212010`

The consolidated acceptance record lists:

| Measurement | Recorded result |
|---|---:|
| RGB samples | 836 |
| Depth samples | 865 |
| IMU samples | 3,007 |
| RGB observed rate | 13.9054 Hz |
| Depth observed rate | 14.4043 Hz |
| IMU observed rate | 50.00005 Hz |
| RGB–Depth accepted pairs | 821 |
| Unmatched RGB | 15 |
| Unmatched Depth | 44 |
| Common host timestamp interval | 59.981893 s |

These figures describe the recorded dataset and its software-level observations. The RGB–Depth pairing result is not camera–IMU synchronization evidence. The observed camera rates in this capture also do not demonstrate the requested 30 Hz camera target.

## 6.2 Separate RGB–Depth association record

A separate historical RGB–Depth association record reports:

- 821 pairs.
- 10 unmatched RGB frames.
- 50 unmatched Depth frames.
- 16.667 ms pairing tolerance.
- 0.0659 ms median absolute timestamp difference.
- 0.0662 ms P95 absolute timestamp difference.

These figures belong to a separate RGB–Depth association assessment and should not be merged with the B4.4 camera–IMU arrival statistics or silently substituted for the concurrent dataset's 10 ms association result.

**Reconciliation note:** The project source records contain different association summaries with different unmatched-frame counts and tolerances. They are retained as distinct evidence records because the available material does not establish that they are the same run or configuration.

## 6.3 Historical camera and IMU timing observations

The camera and IMU historical capture statistics are recorded in SM-B.2 and B4.3. They must remain associated with their original capture IDs. In particular:

- Camera captures `20261026_203917` and `20261026_211906` were separate sessions.
- IMU captures `20261026_203459` and `20261026_211803` were separate sessions.
- The concurrent capture `20261026_212010` is a separate dataset.

Do not combine these separate captures into a single synchronized test.

---

# 7. Commands and execution traceability

## 7.1 Historical commands preserved

The exact command explicitly retained in the SM-B.1 project record for RealSense parameter inspection is:

```bash
ros2 param list /camera/camera
```

The camera launch configuration preserved in project setup notes is:

```bash
source /opt/ros/humble/setup.bash

ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true \
  enable_depth:=true \
  align_depth.enable:=true
```

The SM-B.2 and B4.3/B4.4 source records do not preserve a complete, attributable terminal-command transcript for every analysis operation.

## 7.2 Suggested non-destructive inspection commands

The following commands are provided for future reproduction/inspection. Unless a corresponding output was archived, they must not be represented as commands definitely executed during the historical analysis.

```bash
# List camera and IMU topics
ros2 topic list | grep -E 'camera|imu'

# Inspect RGB topic type and publisher information
ros2 topic info /camera/camera/color/image_raw -v

# Inspect one RGB message, including header.stamp
ros2 topic echo /camera/camera/color/image_raw --once

# Inspect Depth topic type and publisher information
ros2 topic info /camera/camera/depth/image_rect_raw -v

# Inspect one Depth message, including header.stamp
ros2 topic echo /camera/camera/depth/image_rect_raw --once

# Inspect custom IMU topic type and publisher information
ros2 topic info /sensor/imu -v

# Inspect one custom IMU message, including header.stamp
ros2 topic echo /sensor/imu --once

# Inspect RealSense node parameters
ros2 param list /camera/camera
```

For dataset inspection, the SM-B.2 source preserves the dataset location and filenames:

```bash
cd ~/Autonomous-ISR-VTOL/data/concurrent_sensor_captures/20261026_212010
ls -lh
```

If the files are present, the following commands inspect the first rows:

```bash
head -n 5 rgb_timing.csv
head -n 5 depth_timing.csv
head -n 5 imu.csv
```

These are inspection commands, not calibration procedures. They do not calculate or validate a physical camera–IMU temporal offset.

## 7.3 Command-history limitation

The source records preserve dataset paths, filenames, metadata, reported statistics, selected ROS commands, and source-code timestamp mechanisms. They do not preserve a complete command-by-command terminal history for every SM-B.2, B4.3 or B4.4 analysis.

No missing logger launch command, analysis invocation, script revision, or command-line argument has been invented in this consolidated report.

If the original terminal history, shell transcript, analysis script or saved notebook becomes available, it should be attached as a separate execution log.

---

# 8. Consolidated findings and limitations register

| ID | Finding / unresolved requirement | Status | Evidence / reason |
|---|---|---|---|
| SM-B-L01 | D455 RGB and Depth ROS topics and header timestamp fields identified | Established | SM-B.1 provenance record |
| SM-B-L02 | Active D455 timestamp domain for historical capture | Open | SDK domains reviewed; active domain not conclusively established |
| SM-B-L03 | D455 exposure-time and Depth measurement-time semantics | Open | Physical timestamp semantics unverified |
| SM-B-L04 | Strix `RAW_IMU.time_usec` field and microsecond unit identified | Established | SM-B.1 logger provenance |
| SM-B-L05 | Strix firmware timestamp origin and measurement semantics | Open | UNIX epoch versus boot-relative and physical sample event unresolved |
| SM-B-L06 | Host callback and host receive timestamp mechanisms identified | Established | `time.monotonic_ns()` paths documented |
| SM-B-L07 | ROS IMU publisher timestamp assignment identified | Established | Uses `self.get_clock().now().to_msg()` |
| SM-B-L08 | Timestamp progression and duplicate/regression findings reviewed | Completed with limitations | Capture-specific results recorded |
| SM-B-L09 | Camera output rate consistent at requested 30 Hz across captures | Not demonstrated | One historical capture approximately 29.3 Hz; another approximately 15 Hz |
| SM-B-L10 | Historical camera long intervals explained | Open | Root cause not established |
| SM-B-L11 | Historical IMU timestamp discontinuities explained | Open | Very large positive intervals; cause unknown |
| SM-B-L12 | Application-specific jitter/gap/latency thresholds approved | Not demonstrated | Formal thresholds not present in reviewed evidence |
| SM-B-L13 | Calibrated D455-to-host clock mapping | Not demonstrated | No validated mapping |
| SM-B-L14 | Calibrated Strix-to-host clock mapping | Not demonstrated | No validated mapping |
| SM-B-L15 | Relative clock offset and drift | Not demonstrated | No defensible calibrated values |
| SM-B-L16 | Camera–IMU host-arrival relationship characterized | Established as observation | B4.4 median/P95 statistics |
| SM-B-L17 | Physical camera–IMU measurement-time offset | Not demonstrated | Host-arrival data is not physical measurement-time evidence |
| SM-B-L18 | Validated camera–IMU temporal calibration | Not demonstrated | Existing evidence insufficient |
| SM-B-L19 | Physical camera–IMU extrinsic calibration | Not demonstrated by these records | Frame/transform review is not physical calibration |
| SM-B-L20 | Physical camera–IMU hardware synchronization | Not demonstrated | No physical synchronization test result in these records |
| SM-B-L21 | Long-duration timing qualification | Not demonstrated | Available captures do not establish longer-duration performance |
| SM-B-L22 | Flight/system-level estimator or navigation performance | Outside scope | SM-B timing evidence is not system-level performance evidence |

---

# 9. Consolidated acceptance disposition

## 9.1 Work-package status

| Work package | Activity | Final disposition |
|---|---|---|
| SM-B.1 | Camera and IMU Timestamp Provenance | Completed with limitations |
| SM-B.2 | Timestamp Integrity and Data Continuity | Analysis/evidence review completed; conditional acceptance |
| B4.3 | Clock-Domain Relationship | Completed with limitations |
| B4.4 | Camera–IMU Temporal Relationship | Completed with limitations |

The B4.3 and B4.4 labels are retained from the supplied source document. They are not silently renamed as SM-B.3 or SM-B.4 because the project records use both SM-B-level and B4.x-level work-package terminology.

## 9.2 Requirement-level acceptance matrix

| Requirement | Final status |
|---|---|
| Camera timestamp provenance investigation | Completed with limitations |
| IMU timestamp provenance investigation | Completed with limitations |
| Timestamp integrity investigation | Completed with limitations |
| Data continuity assessment | Conditional |
| Clock-domain investigation | Completed with limitations |
| Camera–IMU temporal investigation | Completed with limitations |
| Camera timestamp integrity | Conditional |
| IMU timestamp integrity | Conditional |
| RGB–Depth software association | Pass for the identified dataset/configuration only |
| Concurrent sensor logging | Pass for the identified recorded session |
| Physical camera–IMU synchronization | Not demonstrated |
| Clock offset and drift calibration | Not demonstrated |
| Consistent 30 Hz camera output across reviewed captures | Not demonstrated |
| Formal system timing tolerance acceptance | Not demonstrated |
| Overall SM-B | Conditional |

## 9.3 What can be claimed

- Camera and IMU timestamp fields and relevant software paths have been identified.
- Sensor timestamps, ROS timestamps and host-observation timestamps have been distinguished.
- Timestamp progression, interval distributions, observed rates, monotonicity and discontinuities have been reviewed for the listed captures.
- RGB–Depth software timestamp association has been assessed for the identified dataset/configurations.
- Concurrent host-arrival logging evidence exists for the identified session.
- Clock-domain uncertainty, apparent offset limitations and drift limitations have been documented.
- The available camera callback and IMU receive-time relationship has been characterized.
- Calibration applicability and offline evidence limitations have been documented.

## 9.4 What must not be claimed

- That the D455 and Strix clocks are synchronized.
- That host callback/receive differences are physical measurement-time offsets.
- That a calibrated camera-to-host or Strix-to-host clock mapping exists.
- That relative clock drift has been measured.
- That a validated camera–IMU temporal calibration has been completed.
- That physical camera–IMU hardware synchronization has been implemented or demonstrated.
- That physical camera–IMU extrinsic calibration has been completed.
- That the camera consistently achieved the requested 30 Hz rate across the reviewed captures.
- That the unexplained camera and IMU timing anomalies have been resolved.
- That timing performance has passed application-specific acceptance thresholds not yet formally defined.

---

# 10. Final engineering conclusion

The supplied SM-B records establish a meaningful evidence base for camera and IMU timestamp provenance, timestamp integrity, data continuity, clock-domain assessment, and the preliminary camera–IMU temporal relationship.

**SM-B.1** identified the D455 RGB/Depth timestamp fields, Strix MAVLink `RAW_IMU.time_usec`, Jetson host callback/receive timestamps, and ROS IMU publication timestamp behavior. The active camera timestamp domain and exact Strix firmware timestamp semantics remain unresolved.

**SM-B.2** characterized the available recorded datasets. It found monotonic timestamp sequences in the reported concurrent capture, but also long camera intervals, approximately 15 Hz camera output in a 30 Hz-requested capture, and very large positive timestamp discontinuities in separate historical IMU captures. The root causes and application-specific timing thresholds remain open. RGB–Depth software association was validated for the identified dataset/configuration, but it does not prove physical synchronization.

**B4.3** reviewed the relationship between camera, Strix and host clock domains. The available evidence did not establish calibrated clock mappings, relative clock offset, or relative drift.

**B4.4** reviewed whether camera and IMU measurements could be related in physical time. The available host-arrival statistics characterize software-observed timing only. They do not establish a physical camera–IMU measurement-time offset or validated temporal calibration.

## Final status

- **SM-B.1 — Camera and IMU Timestamp Provenance: Completed with limitations.**
- **SM-B.2 — Timestamp Integrity and Data Continuity: Analysis complete; conditional acceptance.**
- **B4.3 — Clock-Domain Relationship: Completed with limitations.**
- **B4.4 — Camera–IMU Temporal Relationship: Completed with limitations.**
- **Overall SM-B: CONDITIONAL.**

The evidence review and documentation activities recorded in these source files are complete to the stated scope. The original engineering objective of verified real-hardware camera–IMU synchronization remains open. Independent clock calibration, physical measurement-time alignment, hardware synchronization validation, anomaly root-cause closure, and formal timing tolerance acceptance must not be marked complete without additional evidence.

**Acceptance statement:** SM-B has documented timestamp provenance and characterized important timing behaviours of the D455 and Strix IMU. The current evidence supports software-level timing observations and limited dataset-specific association results. It does not support a claim of calibrated physical camera–IMU synchronization or fully accepted timing performance.

---

# 11. Source records and traceability

This consolidated document was prepared from the following supplied project files:

1. `smb.1.md` — SM-B.1 Camera and IMU Timestamp Provenance.
2. `smb.2.md` — SM-B.2 Timestamp Integrity and Data Continuity.
3. `smb.3.md` — Consolidated B4.3 Clock-Domain Relationship and B4.4 Camera–IMU Temporal Relationship.

The source records refer to the following supporting project documents and evidence:

- `SM_B4_3_Clock_Domain_Relationship.md`
- `SM_B4_4_Calibration_Applicability_and_Limitations.md`
- `SM_B4_4_5_Final_Camera_IMU_Temporal_Relationship_Record.md`
- `Synchronization acceptance criteria.txt`
- `SM-B3— Timing and synchronization.txt`
- `Strix RealSense Synchronization Plan.txt`
- `session_metadata.json`
- `rgb_timing.csv`
- `depth_timing.csv`
- `imu.csv`
- `sm02b_association_10ms/matched_pairs.csv`
- `sm02b_association_10ms/unmatched_frames.csv`
- `sm02b_association_10ms/summary.json`

Where source records contain different datasets, capture IDs, pairing tolerances, or unmatched-frame counts, those results are retained as separate evidence rather than combined into a synthetic result. No missing measurements, command history, calibration values, or hardware synchronization results have been inferred.

---

**End of document.**


---

# 12. Final evidence update — FCU/ROS clock-rate characterization and acceptance reconciliation

**Update status:** Incorporated into the final SM-B record  
**Supporting workstream evidence:** SM-C.1 synchronization investigation records  
**Evidence reviewed:** 150-second RAW_IMU comparison; 30-second MAVLink TIMESYNC capture; MAVROS `timesync_status` observation; MAVROS implementation/disassembly review  
**Important scope:** This update adds a measured FCU↔ROS clock-rate characterization. It does not establish D455↔Strix physical measurement-time synchronization.

## 12.1 Why this update is required

The earlier B4.3 sections correctly stated that the October camera/IMU timestamp comparisons did not establish a calibrated offset or relative drift. Subsequent SM-C.1 work produced additional independent evidence from the FCU/MAVLink TIMESYNC path.

The earlier broad statement that “relative clock drift was not measured” is therefore superseded in a narrow sense:

- A relative clock-rate discrepancy between the FCU timestamp clock and ROS time was measured.
- A second TIMESYNC-based regression independently measured a similar relative-rate discrepancy.
- The observed MAVROS offset evolution is consistent with that discrepancy.
- The actual effectiveness of MAVROS drift compensation remains unverified.
- The results do not provide a calibrated D455-to-host, Strix-to-host, or D455-to-Strix measurement-time mapping.

The distinction is between **measuring a relative rate in a defined pair of timestamp streams** and **completing a calibrated clock mapping suitable for physical sensor-time alignment**.

## 12.2 RAW_IMU capture — 150-second comparison

The recorded experiment compared FCU/MAVLink timestamp progression, ROS timestamp progression and Jetson host monotonic elapsed time.

| Measurement | Recorded result |
|---|---:|
| Capture duration | 150 s |
| `RAW_IMU` messages | 7,428 |
| FCU timestamp duration | 148.540 s |
| ROS timestamp duration | 148.715 s |
| Host monotonic duration | 150.004 s |
| Relative clock-rate regression | **+1,175.095 ppm (ROS relative to FCU)** |

**Interpretation:** During this capture, the ROS timestamp interval advanced faster than the FCU timestamp interval. The measured relative-rate difference was approximately 0.1175%.

This is a rate comparison over the recorded interval. It is not, by itself, a complete clock calibration. In particular, it does not establish the absolute clock offset, the physical meaning of every timestamp event, the uncertainty of a sensor-to-host mapping, or the residual error after MAVROS synchronization processing.

## 12.3 Independent TIMESYNC capture — 30 seconds

A separate 30-second TIMESYNC observation provided another set of timestamp pairs.

| Measurement | Recorded result |
|---|---:|
| TIMESYNC messages | 299 |
| Valid timestamp pairs | 296 |
| Zero `tc1` messages | 3 |
| Zero `ts1` messages | 0 |
| Approximate message frequency | 10 Hz |

Regression results:

| Comparison | Relative rate difference |
|---|---:|
| `tc1` relative to `ts1` | **−1,169.937 ppm** |
| `ts1` relative to ROS | **+0.606 ppm** |

The TIMESYNC regression independently supports a persistent relative clock-rate difference in the FCU/ROS timing path. The signs in this table are retained exactly as recorded for the stated comparison directions; they should not be compared without preserving the direction and independent-variable convention used by the regression.

## 12.4 MAVROS `timesync_status` observation

The estimated offset reported through MAVROS `timesync_status` changed by approximately **11.775 ms over approximately 10.1 seconds** in one observation period.

This observed offset evolution is consistent in scale with the relative clock-rate discrepancy measured in the two regressions.

**Limitation:** An evolving estimated offset is not proof that the estimator has converged, that the secondary estimator state has the intended drift units, or that the residual synchronization error is within an application-defined tolerance.

## 12.5 MAVROS implementation review

The SM-C.1 investigation reviewed the MAVROS time synchronization implementation and disassembly. The findings below are implementation observations, not a complete mathematical reconstruction or a performance validation.

### Reviewed code paths

- `SystemTimePlugin::handle_timesync()`
- `SystemTimePlugin::timesync_cb()`
- Estimator implementation around addresses `0x5f3960–0x5f4100`
- Handler/disassembly range `0x5f3800–0x5f3960`

### Observed implementation behaviour

- MAVROS obtains local ROS time in nanoseconds.
- TIMESYNC requests and responses are constructed and handled.
- The handler calculates a time difference involving received timestamp fields and local time.
- Configured thresholds are checked.
- An internal counter is updated.
- An adaptive estimator update path is present.
- Alpha/beta gain adaptation is present, including interpolation between initial and final gains.
- The main offset estimate is stored in an internal state at offset `+448`.
- A secondary state at `+456` participates in estimator updates; its exact physical meaning and units remain unconfirmed.
- A counter is present at `+464`.
- Gain-related states are present at `+472`, `+480`, `+488`, `+492`, `+496`, and `+500`.
- The estimated offset is converted to an integer and stored in UAS synchronization offset at `+0xDE8`.

### Implementation-review status

| Investigation item | Evidence-based status |
|---|---|
| RAW_IMU timestamp source | Established |
| RAW_IMU timestamp conversion | Established |
| Stored offset application | Established |
| TIMESYNC request/response handling | Partially established |
| Adaptive estimator existence | Established |
| Alpha/beta gain adaptation | Established |
| Secondary estimator state semantics | Pending |
| Exact estimator equations | Partially established |
| Relative clock-rate discrepancy | Measured |
| Actual drift-correction performance | Not verified |
| Root cause of clock discrepancy | Open |

The implementation review supports the conclusion that MAVROS maintains more than a single immutable offset. It does not prove that the adaptive estimator fully compensates for the measured rate difference under the tested operating conditions.

## 12.6 Commands and command-level traceability

This section separates commands explicitly preserved in the project records from measurements for which the original capture/analysis invocation was not preserved.

### A. Exact commands preserved in the engineering record

**Inspect RealSense node parameters:**

```bash
ros2 param list /camera/camera
```

**Dump MAVROS time synchronization parameters:**

```bash
ros2 param dump /uas1/mavros/time
```

The parameter namespace was identified as `/uas1/mavros/time`. The recorded parameter set included `timesync_mode`, `timesync_rate`, initial/final alpha and beta gains, `convergence_window`, `max_deviation_sample`, `max_rtt_sample`, `system_time_rate`, and `time_ref_source`. The project instruction at the time was to inspect the configuration without modifying it.

**Disassemble the MAVROS handler range:**

```bash
objdump -d -C \
  --start-address=0x5f3800 \
  --stop-address=0x5f3960 \
  /opt/ros/humble/lib/libmavros_plugins.so
```

The command and address range are preserved in the SM-C.1 record. The output was used to inspect the handler's ROS-time acquisition, timestamp-difference processing, threshold checks, counter update and estimator branch.

**Camera acquisition context preserved in SM-B.1:**

```bash
source /opt/ros/humble/setup.bash

ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true \
  enable_depth:=true \
  align_depth.enable:=true
```

**ROS topic and timestamp inspection commands preserved as inspection procedures:**

```bash
ros2 topic list | grep -E 'camera|imu'

ros2 topic info /camera/camera/color/image_raw -v
ros2 topic echo /camera/camera/color/image_raw --once

ros2 topic info /camera/camera/depth/image_rect_raw -v
ros2 topic echo /camera/camera/depth/image_rect_raw --once

ros2 topic info /sensor/imu -v
ros2 topic echo /sensor/imu --once

ros2 param list /camera/camera
```

These commands inspect ROS interfaces and message headers. They do not calculate a physical camera–IMU offset.

### B. Capture and analysis operations for which exact invocations are not preserved

The source material records the completed 150-second RAW_IMU capture, the 30-second TIMESYNC capture, the resulting counts/durations/regression values, and the `timesync_status` observation. However, it does not preserve a complete attributable shell transcript containing:

- the exact capture script or executable path;
- the exact command-line arguments used to start each capture;
- the exact CSV/log filenames for these two later captures;
- the exact regression-analysis script invocation and revision;
- the complete raw output used to calculate each ppm result;
- the exact command used to monitor `timesync_status`.

Accordingly, this document does **not** fabricate commands such as a guessed `python3 capture_*.py` invocation or a guessed `ros2 topic echo` command for the historical measurement. The numerical results are retained as recorded engineering evidence, while command-level reproduction is marked incomplete.

### C. Reproducibility requirements for the next validation run

For a future repeat, archive the following together:

1. Exact shell command and working directory.
2. Capture script path, revision/hash and command-line arguments.
3. Raw capture files, not only summary statistics.
4. Start/end timestamps and the clock domain for each field.
5. Analysis script path, revision/hash and full invocation.
6. Regression definition, independent/dependent variables, units and sign convention.
7. Excluded samples and rejection criteria.
8. Output summary and plots.
9. MAVROS parameter dump from the same run.
10. `timesync_status` data over the same observation interval.

Do not change MAVROS parameters, FCU firmware or FCU clock configuration as part of a measurement-only repeat unless a separately approved change is explicitly intended and documented.

## 12.7 Clock-rate result — engineering interpretation

The two measured relative-rate results are close in magnitude:

- RAW_IMU comparison: +1,175.095 ppm, ROS relative to FCU.
- TIMESYNC regression: −1,169.937 ppm, `tc1` relative to `ts1`.

The comparison directions differ, so the numerical signs are not interchangeable. The engineering conclusion is that both observations support a relative rate discrepancy of approximately 1.17 × 10³ ppm in the FCU/ROS timing path during the recorded observations.

The separate `ts1`-to-ROS result of +0.606 ppm indicates a much smaller relative rate difference for that comparison over its capture. These are capture-specific regression results; no uncertainty interval or long-duration stability bound is supplied in the reviewed record.

**Do not infer:**

- that the FCU clock is defective;
- that the ROS clock is defective;
- that the measured discrepancy is caused by a specific oscillator, firmware, driver or configuration;
- that MAVROS has successfully removed the discrepancy;
- that the D455 clock has the same rate relationship;
- that camera exposure time and IMU sample time are physically aligned.

## 12.8 Revised clock and synchronization status

| Requirement | Updated evidence | Final status |
|---|---|---|
| FCU↔ROS relative clock-rate characterization | 150 s RAW_IMU regression: +1,175.095 ppm ROS relative to FCU; independent 30 s TIMESYNC regression: −1,169.937 ppm for `tc1` relative to `ts1` and +0.606 ppm for `ts1` relative to ROS | **Measured — completed with limitations** |
| Absolute FCU↔ROS clock offset calibration | Offset evolution observed, but no accepted absolute mapping with uncertainty and event semantics | **Not demonstrated** |
| MAVROS drift compensation performance | Adaptive estimator and gain adaptation observed; residual drift/convergence performance not validated | **Pending validation** |
| D455↔Jetson clock mapping | Active D455 timestamp domain and physical timestamp semantics remain unresolved | **Not demonstrated** |
| Strix↔Jetson measurement-time mapping | `RAW_IMU.time_usec` origin and exact sample-time semantics remain unresolved | **Not demonstrated** |
| D455↔Strix measurement-time mapping | No validated common measurement-time mapping | **Not demonstrated** |
| Physical camera–IMU synchronization | No physical exposure/sample-time synchronization result | **Not demonstrated** |

## 12.9 Revised consolidated acceptance matrix

This matrix is the current controlling interpretation of the complete SM-B evidence. Where an earlier section gives a broader historical status, this table supersedes it.

| Requirement | Actual evidence and result | Updated status |
|---|---|---|
| Camera and IMU timestamp provenance | D455 RGB/Depth header fields and callback timing identified; Strix `RAW_IMU.time_usec`, host receive timestamp and ROS IMU header assignment identified. Active D455 timestamp domain and Strix timestamp origin/sample-time semantics remain unresolved. | **Completed with limitations** |
| Timestamp integrity and continuity | Monotonicity, duplicates/regressions, interval distributions, observed rates and gaps reviewed for the listed captures. Long camera intervals and historical IMU timestamp discontinuities remain unexplained. | **Analysis complete; conditional acceptance** |
| RGB–Depth software association | Concurrent dataset: 821 accepted pairs, 15 unmatched RGB, 44 unmatched Depth, 10 ms tolerance; median absolute header difference 0.065186 ms, P95 0.066162 ms, maximum 0.066163 ms. | **Pass for the identified dataset/configuration only** |
| FCU↔ROS relative clock-rate characterization | 150-second RAW_IMU and independent 30-second TIMESYNC regressions show approximately 1,170–1,175 ppm relative rate discrepancy, with comparison direction retained as recorded. | **Measured — completed with limitations** |
| Calibrated clock offset and drift mapping | No accepted absolute mapping with uncertainty; no validated D455↔host, Strix measurement-time↔host or D455↔Strix mapping. | **Partially characterized; calibration not demonstrated** |
| MAVROS drift compensation | Adaptive estimator and alpha/beta gain adaptation observed; secondary state semantics and residual correction performance remain unverified. | **Pending validation** |
| Camera–IMU host-arrival relationship | RGB callback–IMU receive median absolute difference 4.723 ms, P95 9.572 ms; Depth callback–IMU receive median 5.062 ms, P95 9.570 ms. These are host-observation statistics. | **Characterized as observation only** |
| Physical camera–IMU synchronization | No physical exposure-time to IMU sample-time offset or hardware synchronization test result. | **Not demonstrated** |
| Consistent 30 Hz camera output across reviewed captures | `20261026_203917`: RGB 29.32 Hz, Depth 29.337 Hz; `20261026_211906`: both 14.988 Hz; concurrent dataset has approximately 15 Hz median-derived camera rates, with separate acceptance summary rates also recorded. | **Not demonstrated** |
| Formal system timing tolerance acceptance | Requirements/evidence review performed, but complete application-specific numerical jitter, gap, latency and cross-sensor measurement-time error limits with pass/fail evidence are not established in the reviewed record. | **Conditional — quantitative acceptance pending** |
| Overall SM-B | Provenance and timing characterization completed to stated scope; clock-rate discrepancy measured; physical synchronization, calibrated mappings, drift-compensation validation, anomaly root-cause closure and quantitative acceptance remain open. | **CONDITIONAL** |

## 12.10 Final SM-B conclusion — updated

The project has progressed beyond the initial timestamp-provenance and host-arrival analysis. The additional SM-C.1 evidence establishes a measurable FCU↔ROS relative clock-rate discrepancy and provides an independent TIMESYNC regression that supports the same general finding. MAVROS implementation review also establishes the presence of an adaptive time-sync estimator and alpha/beta gain adaptation.

These findings are important and should be retained as completed engineering investigation. They do **not** close clock calibration or physical camera–IMU synchronization.

The final claims supported by the evidence are:

1. D455 RGB/Depth, Strix RAW_IMU, Jetson host and ROS timestamp paths have been documented.
2. Timestamp integrity and data continuity have been characterized for the listed captures, with anomalies retained.
3. RGB–Depth software association has been validated for the identified dataset/configuration only.
4. FCU↔ROS relative clock-rate discrepancy has been measured in two separate captures.
5. MAVROS adaptive estimator implementation has been inspected at a preliminary implementation-analysis level.
6. Actual drift compensation performance has not been validated.
7. Absolute clock offset calibration and a validated common sensor measurement-time mapping have not been demonstrated.
8. Physical camera–IMU synchronization and camera–IMU temporal calibration have not been demonstrated.
9. Consistent 30 Hz camera output and formal quantitative timing tolerance acceptance have not been demonstrated.
