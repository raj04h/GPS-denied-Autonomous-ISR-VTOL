# SM-E --- Integrated Sensor Management Acceptance

**Project:** Autonomous AI --- GPS-Denied Autonomous UAV\
**Document:** `SM-E.md`\
**Evidence cut-off:** 09 December 2026\
**Final disposition:** **CONDITIONALLY ACCEPTED --- SOFTWARE BASELINE
ACCEPTED; PHYSICAL CALIBRATION DEPENDENCIES OPEN**

------------------------------------------------------------------------

## 1. Purpose and scope

SM-E is the integrated acceptance gate for Sensor Management. It
assesses whether the evidence from the four implementation workstreams
is mutually consistent and whether the subsystem baseline can be
accepted within clearly defined limits.

-   **SM-A --- Acquisition & Interface:** establishes sensor acquisition
    and software interfaces.
-   **SM-B --- Timing & Synchronization:** establishes timestamp
    provenance, clock-domain behaviour and temporal relationships.
-   **SM-C --- Calibration & Coordinates:** establishes camera/IMU
    calibration records and coordinate-reference consistency.
-   **SM-D --- Sensor Health & Data Integrity:** establishes runtime
    health, fault/recovery and recorded-data integrity behaviour.
-   **SM-E --- Integrated Acceptance:** consolidates A--D evidence,
    assesses requirements and records the final disposition.

SM-E is an engineering verification/release activity, not another
implementation phase and not a continuously executing ROS 2 node.

### 1.1 Objectives

1.  Establish one authoritative hardware/software baseline.
2.  Consolidate the latest A--D evidence.
3.  Correct stale findings and identify cross-workstream
    inconsistencies.
4.  Assess requirements against demonstrated evidence, not configuration
    or assumption.
5.  Distinguish completed software verification from remaining physical
    calibration dependencies.
6.  Publish a defensible acceptance decision and closure conditions.

### 1.2 Assessment principles

-   Reuse completed implementation, datasets and test results; do not
    repeat work without a specific evidence gap.
-   A configured feature is not automatically a verified feature.
-   A ROS topic existing is not proof that usable measurements are being
    delivered.
-   A common Jetson host clock does not automatically synchronize
    independent sensor measurement clocks.
-   Sensor measurement timestamps, ROS header stamps, host
    callback/receive timestamps, USB buffering and scheduling latency
    are distinct.
-   Host-arrival timing is not exposure-time or inertial
    measurement-time alignment.
-   RGB--Depth software association is not proof of physical camera--IMU
    synchronization.
-   A connected TF tree or documented frame convention is not, by
    itself, proof of independently validated numerical extrinsics.
-   Every result must state what was measured and what it does not
    prove.

## 2. Fixed SM-E execution structure

The approved structure contains exactly three sequential subtasks.

  ------------------------------------------------------------------------
  Subtask           Name               Purpose           Deliverable
  ----------------- ------------------ ----------------- -----------------
  E1                Cross-Workstream   Reconcile A--D    Corrected
                    Consistency Review evidence,         findings register
                                       interfaces,       
                                       timestamps,       
                                       frames and        
                                       ownership         

  E2                Requirement        Assess            Requirement
                    Assessment         requirements      assessment matrix
                                       against           
                                       consolidated      
                                       evidence          

  E3                Final Baseline &   Freeze baseline,  Final acceptance
                    Acceptance         limitations,      record
                                       dependencies and  
                                       disposition       
  ------------------------------------------------------------------------

E1, E2 and E3 are completed and closed. They are not to be reopened
merely to repeat completed software work. Reopening requires new
evidence, a changed baseline or a specific contradiction.

## 3. Hardware and software baseline

  ----------------------------------------------------------------------------
  Element                 Accepted baseline            Evidence /
                                                       qualification
  ----------------------- ---------------------------- -----------------------
  Onboard compute         NVIDIA Jetson Orin NX        Corrected authoritative
                                                       baseline; do not carry
                                                       forward Orin Nano

  RGB/Depth camera        Intel RealSense D455         Device investigated
                                                       directly

  Camera serial           `235422301824`               Device-reported

  Camera firmware         `5.17.0.9`                   Device-reported

  Camera Product ID       `0B5C`                       Device-reported

  SDK used for direct     librealsense 2.58.4          Test environment
  metadata test                                        

  Camera SDK IMU          BMI085                       SDK observation;
  identification                                       distinct from Strix
                                                       flight IMUs

  Flight controller       ZeroDrag Strix R0.1 / H7     User-confirmed board

  MCU                     STM32H743                    Board specification
                                                       supplied for project

  Flight-controller IMUs  Dual ICM42688P               Board specification
                                                       supplied for project

  Flight-controller USB   `1209:5740`                  Host USB enumeration
  ID                                                   

  Flight-controller       `310032001551343131393036`   Host USB enumeration
  serial                                               

  Flight software         ArduPilot                    MAVROS vehicle
                                                       information

  Reported flight         ArduPilot 4.6.1              Decoded from MAVROS
  software version                                     vehicle information

  OS                      Ubuntu 22.04                 Project baseline

  Middleware              ROS 2 Humble                 Project baseline

  V1 physical             USB-only                     D455 USB to Jetson;
  connectivity                                         Strix USB to Jetson;
                                                       Jetson USB-C connection
                                                       to engineering laptop

  Physical camera--FCU    Not installed                V1 architecture remains
  sync wire                                            USB-only
  ----------------------------------------------------------------------------

**Version qualification:** The evidence establishes the platform and
reported flight-software version. It does not establish an exact
deployed package lockfile, application commit, or exact installed
ArduPilot source revision. These identifiers must not be invented.

### 3.1 V1 architecture constraint

The accepted V1 architecture remains USB-only. This acceptance document
does not authorize new physical synchronization wiring, PCB changes or
additional hardware. A later V2 hardware revision may evaluate a
different synchronization architecture separately.

## 4. E1 --- Cross-Workstream Consistency Review

### 4.1 Objective and execution

E1 reviewed the latest workstream outputs and corrected earlier findings
that had incorrectly carried completed software work as incomplete. The
review covered:

-   Hardware identity and configuration.
-   Acquisition interfaces and ROS topic ownership.
-   Timestamp sources and clock-domain semantics.
-   Sensor measurement-time versus host-arrival-time distinctions.
-   Camera, IMU, body and optical-frame conventions.
-   Calibration records and transform claims.
-   Health-interface consistency.
-   D2 recovery and D3 replay evidence.
-   The boundary between software association and physical
    synchronization.

E1 was a documentary/evidence-consistency review. It did not restart
sensor acquisition, repeat D2 fault tests, repeat D3 replay tests or
rerun completed calibration work.

### 4.2 Corrected workstream status

  -----------------------------------------------------------------------
  Workstream                          Corrected E1 position
  ----------------------------------- -----------------------------------
  SM-A --- Acquisition & Interface    Software acquisition work completed

  SM-B --- Timing & Synchronization   Software timing investigation
                                      completed within its documented
                                      scope; final camera--IMU
                                      measurement-time synchronization
                                      not demonstrated

  SM-C --- Calibration & Coordinates  Software and documented calibration
                                      work completed; established
                                      frame/axis conventions are
                                      preserved; do not claim unproven
                                      numerical physical extrinsic
                                      validation

  SM-D1 --- Health Monitoring         Completed

  SM-D2 --- Fault & Recovery          Completed within documented
                                      verification scope

  SM-D3 --- Data Integrity & Offline  Completed within documented
  Replay                              CSV-level replay, repeatability and
                                      fault-injection scope
  -----------------------------------------------------------------------

### 4.3 Corrected E1 findings register

  -----------------------------------------------------------------------
  Finding                 Subject                 Corrected disposition
  ----------------------- ----------------------- -----------------------
  E1-F01                  Orin NX versus Orin     **RESOLVED** --- NVIDIA
                          Nano                    Jetson Orin NX is the
                                                  baseline

  E1-F02                  Integrated acquisition  **CLOSED** --- software
                          delivery                acquisition work is
                                                  completed; do not
                                                  retain as open based on
                                                  the older review

  E1-F03                  Camera--IMU timing      **RETAINED** ---
                                                  investigation
                                                  completed, but final
                                                  measurement-time
                                                  synchronization remains
                                                  outstanding

  E1-F04                  Camera calibration      **CORRECTED** ---
                                                  completed software
                                                  calibration work is not
                                                  incomplete; retain only
                                                  specific final
                                                  validation not yet
                                                  evidenced

  E1-F05                  Physical coordinate     **QUALIFIED** --- frame
                          transforms              and axis conventions
                                                  are established; do not
                                                  describe those
                                                  conventions as pending.
                                                  Numerical physical
                                                  transforms and
                                                  independent validation
                                                  are separate evidence
                                                  questions

  E1-F06                  D2 recovery             **CLOSED WITH SCOPE
                                                  LIMIT** --- completed
                                                  within documented test
                                                  scope; not proof of
                                                  flight-level estimator
                                                  continuity or FCU
                                                  fallback

  E1-F07                  D3 replay               **CLOSED WITH SCOPE
                                                  LIMIT** --- CSV-level
                                                  replay, repeatability
                                                  and fault-injection
                                                  checks completed; not
                                                  image-payload
                                                  reconstruction or ROS
                                                  topic playback

  E1-F08                  Health interface        **CONSISTENT** ---
                          consistency             documented health
                                                  interface and D2
                                                  runtime publication are
                                                  aligned

  E1-F09                  RGB--Depth association  **DISTINCTION
                          versus physical         PRESERVED** ---
                          synchronization         software association
                                                  does not establish
                                                  physical exposure-time
                                                  or camera--IMU
                                                  synchronization
  -----------------------------------------------------------------------

### 4.4 Cross-workstream relationships

**SM-A → SM-B --- acquisition and timestamp provenance.** SM-A
establishes the devices and interfaces delivering camera and IMU data.
SM-B evaluates timestamp fields, clock domains and timing semantics. The
review distinguishes sensor-provided measurement/frame timestamps, ROS
header timestamps and host receive/callback timestamps. These are not
interchangeable without an evidenced mapping.

**SM-A → SM-D --- health interface.** The documented health interface is
`/sensor_management/health`, using `std_msgs/msg/String` with JSON
content. D2 runtime health-state publication uses the same interface. E1
found the interface ownership and documented contract consistent.

**SM-B → RGB--Depth association.** Historical software association
recorded 821 accepted pairs, with unmatched frames also reported. This
demonstrates operation of the software association procedure on the
available timestamps. It does not demonstrate a common physical exposure
trigger or camera--IMU hardware synchronization.

**SM-B → SM-C --- temporal dependency.** Visual-inertial integration
requires defensible temporal correspondence. SM-B has characterized
clock and arrival-time behaviour, but the physical camera exposure-time
to IMU measurement-time relationship remains unproven. This limitation
accompanies any integrated calibration claim.

**SM-C --- frame convention versus numerical extrinsics.** The physical
mounting orientation and frame/axis conventions have already been
established, including the camera optical-frame convention and the
agreed camera/body and IMU/body relationships. Do not reopen this
completed convention work. A separate question is whether a complete
numerical rigid transform, including rotation and translation between
the actual camera and IMU sensing references, has been measured and
independently validated. Convention agreement does not automatically
prove numerical extrinsic acceptance.

**SM-D → estimator and flight controller.** D2 verifies documented
health/fault/recovery behaviour within its test scope. It does not
demonstrate VIO/SLAM estimator continuity during sensor loss, FCU safe
fallback, or aircraft controllability under those failures. Those are
separate system-level integration claims.

### 4.5 E1 closure

E1 is closed. The corrected findings register removes stale open items,
retains genuine timing/calibration dependencies, and preserves the
distinction between software completion and physical measurement
validation.

## 5. E2 --- Requirement Assessment

### 5.1 Method

E2 assessed Sensor Management requirements against consolidated evidence
from SM-A through SM-D and the corrected E1 findings.

-   **PASS:** evidence demonstrates the requirement within its defined
    scope.
-   **PARTIAL:** some behaviour/evidence is demonstrated, but a material
    part remains unverified.
-   **FAIL:** evidence demonstrates that the requirement is not
    satisfied.
-   **NOT TESTED:** adequate test evidence is unavailable.

PARTIAL is not a failure. It means the evidence supports a limited claim
but not full acceptance.

### 5.2 Aggregate result

  Assessment state      Count
  ------------------ --------
  PASS                     20
  PARTIAL                   4
  FAIL                      0
  NOT TESTED                0
  **Total**            **24**

The four PARTIAL entries are:

1.  **B-R04** --- Camera--IMU clock relationship.
2.  **B-R05** --- Physical camera--IMU synchronization.
3.  **C-R05** --- Physical sensor-to-body coordinate calibration.
4.  **C-R06** --- Camera--IMU spatial extrinsics.

This count is a requirement assessment, not a percentage-based
declaration that the whole subsystem is fully accepted.

## 6. B-R04 --- Camera--IMU clock relationship

**Assessment: PARTIAL. Investigation completed within the available
dataset.**

### 6.1 Dataset and capture metadata

Existing capture:

`/home/hraj/Autonomous-ISR-VTOL/data/concurrent_sensor_captures/20261026_212010`

Files:

-   `rgb_timing.csv`
-   `depth_timing.csv`
-   `imu.csv`
-   `session_metadata.json`
-   Existing RGB--Depth association results

Capture details:

-   Wall-clock start: `2026-10-26T21:20:10.179104+05:30`
-   Requested duration: 60 seconds
-   Host clock: `time.monotonic_ns`
-   Start monotonic time: `9676548611648 ns`
-   End monotonic time: `9736814578784 ns`
-   Measured elapsed duration: `60.265967 s`

### 6.2 Stream counts and rates

  Stream     Records               Observed rate
  -------- --------- ---------------------------
  RGB            836                  13.9054 Hz
  Depth          865                  14.4043 Hz
  IMU          3,007   approximately 50.00005 Hz

Common host timestamp interval: 59.981893 s.

Host-arrival comparisons:

  Comparison                        Median absolute difference         P95
  ------------------------------- ---------------------------- -----------
  RGB callback to IMU receive                        4.7233 ms   9.5835 ms
  Depth callback to IMU receive                      5.0622 ms   9.5680 ms

These are host-arrival differences, not physical measurement-time
offsets.

### 6.3 Camera header timestamp versus host callback regression

After applying the wall-to-monotonic anchor:

  ---------------------------------------------------------------------------
  Stream            Slope     Residual Residual P95      Maximum      Initial
                                median                  residual       offset
                              absolute                           
  --------- ------------- ------------ ------------ ------------ ------------
  RGB         1.000001360    0.1310 ms    0.4621 ms    1.8493 ms   63.7658 ms
             (+1.360 ppm)                                        

  Depth       1.000003311    0.1942 ms    0.7620 ms    1.6074 ms   65.3702 ms
             (+3.311 ppm)                                        
  ---------------------------------------------------------------------------

These are empirical mappings between camera header timestamps and host
callback observations. They are not independently verified exposure-time
mappings.

### 6.4 IMU device timestamp versus host receive regression

Full-capture fit:

-   Slope: `1.001200133`
-   Apparent relative rate: `+1200.133 ppm`
-   Median absolute residual: `0.4125 ms`
-   P95 residual: `1.2637 ms`
-   Maximum residual: `106.4377 ms`
-   Initial relative offset: `4579.1855 ms`

The first six records had startup transient residuals:

`+106.438, +87.430, +67.424, +47.854, +28.044, +8.505 ms`

After excluding startup samples:

  -----------------------------------------------------------------------
  Fit window      Apparent relative    Median absolute       P95 residual
                               rate           residual 
  -------------- ------------------ ------------------ ------------------
  After first 6       +1211.679 ppm          0.3515 ms          1.2110 ms

  After first 20      +1211.635 ppm          0.3520 ms          1.1919 ms
  -----------------------------------------------------------------------

Monotonicity:

-   IMU sensor timestamp regressions: 0
-   Host timestamp regressions: 0

Sampling intervals:

-   Sensor timestamp median: 20.003 ms
-   Sensor timestamp maximum: 20.713 ms
-   Host receive interval median: 19.982 ms
-   Host receive interval maximum: 25.020 ms

Endpoint comparison:

-   Sensor elapsed: 60.119942 s
-   Host elapsed: 60.085710 s
-   Difference: −34.232 ms
-   Relative difference: −569.400 ppm

Segment slopes varied. The first segment showed a startup anomaly; later
segments were comparatively consistent around +1,225 ppm. Receive
latency remains part of the observed relationship. These results do not
establish the true IMU oscillator rate or a calibrated sensor-to-host
mapping.

### 6.5 B-R04 conclusion

The dataset supports timestamp monotonicity, sample interval,
host-arrival and empirical regression characterization. It does not
establish a validated camera-to-IMU measurement-time offset or drift.
B-R04 investigation is complete within the available dataset, but
acceptance remains PARTIAL. B-R05 adds metadata and FCU--Jetson timing
evidence but does not supply the missing exposure-time and concurrent
IMU measurement alignment.

## 7. B-R05 --- Updated timing and synchronization evidence

B-R05 was investigated through ROS graph inspection, D455 metadata
inspection, direct SDK metadata testing, MAVROS TIMESYNC analysis,
ArduPilot source review and a concurrent ROS bag capture.

### 7.1 ROS graph and correct IMU stream

The correct raw Strix IMU topic is:

`/uas1/mavros/imu/data_raw`

The previously referenced `/sensor/imu` was not the correct topic for
this system.

Relevant topics observed:

-   `/camera/camera/color/camera_info`
-   `/camera/camera/color/image_raw`
-   `/camera/camera/color/metadata`
-   `/camera/camera/depth/camera_info`
-   `/camera/camera/depth/image_rect_raw`
-   `/camera/camera/depth/metadata`
-   `/uas1/mavros/cam_imu_sync/cam_imu_stamp`
-   `/uas1/mavros/imu/data`
-   `/uas1/mavros/imu/data_raw`
-   `/uas1/mavros/imu/diff_pressure`
-   `/uas1/mavros/imu/mag`
-   `/uas1/mavros/time_reference`
-   `/uas1/mavros/timesync_status`

Raw IMU observations:

-   Publisher available at approximately 49.94--49.96 Hz.
-   Message type: `sensor_msgs/msg/Imu`.
-   Frame ID: `base_link`.
-   Angular velocity and linear acceleration populated.
-   Orientation is an identity placeholder with covariance\[0\] = −1,
    indicating orientation unavailable in this raw measurement message.
-   The processed `/uas1/mavros/imu/data` endpoint existed, but no
    message delivery was observed during the recorded echo/rate
    inspection.

RGB image topic was `sensor_msgs/msg/Image`, with one publisher and zero
subscribers at the time of inspection. The raw IMU publisher used
BEST_EFFORT / VOLATILE QoS; the RGB publisher was observed with RELIABLE
/ TRANSIENT_LOCAL QoS. These are point-in-time graph observations, not
permanent guarantees for every launch configuration.

Independently sampled camera and IMU header timestamps were not
simultaneous observations. Their numerical difference is not a
calibrated clock offset.

### 7.2 D455 metadata and timestamp semantics

Metadata topics:

-   `/camera/camera/color/metadata`
-   `/camera/camera/depth/metadata`

Message type: `realsense2_camera_msgs/msg/Metadata`, containing a
header, frame ID and JSON metadata.

Observed JSON fields included:

-   `frame_number`
-   `clock_domain`
-   `frame_timestamp`
-   `hw_timestamp`
-   `time_of_arrival`
-   `backend_timestamp`
-   `actual_fps`
-   `raw_frame_size`

The inspected records did not contain `sensor_timestamp` or
`actual_exposure`.

Direct C++ SDK metadata test: librealsense 2.58.4, D455 serial
`235422301824`, firmware `5.17.0.9`.

  -----------------------------------------------------------------------
  Metadata field                      Test result
  ----------------------------------- -----------------------------------
  `SENSOR_TIMESTAMP`                  Not supported by the tested
                                      device/firmware/stream interface

  `FRAME_TIMESTAMP`                   Supported; increasing values
                                      observed

  `ACTUAL_EXPOSURE`                   Not supported by the tested
                                      interface

  `get_timestamp()` domain            Global Time
  -----------------------------------------------------------------------

Relevant SDK semantics:

-   `SENSOR_TIMESTAMP`: middle of sensor exposure; requires metadata
    support.
-   `FRAME_TIMESTAMP`: beginning of frame readout/transfer.
-   `TIME_OF_ARRIVAL`: host userspace arrival.
-   `BACKEND_TIMESTAMP`: USB transfer into host kernel driver.
-   `ACTUAL_EXPOSURE`: exposure duration.

**Interpretation:** The tested D455 interface provided frame-readout
timestamp information and Global Time. It did not provide exposure
midpoint or exposure duration through the tested metadata path. This
does not prove every D455 mode or future firmware is incapable of
exposing these fields; it records the result for the tested device,
firmware, stream and SDK.

**B-R05.1: PARTIAL.** Frame timestamp and Global Time metadata are
available, but exposure midpoint and duration were unavailable through
the tested interface. Exposure-to-host latency cannot be established
from these records.

### 7.3 MAVROS TIMESYNC configuration and measurements

Observed MAVROS parameters:

  Parameter                                Value
  ---------------------------------- -----------
  `time_ref_source`                        `fcu`
  `timesync_mode`                      `MAVLINK`
  `timesync_rate`                      `10.0` Hz
  `timesync_alpha_initial`                `0.05`
  `timesync_alpha_final`                 `0.003`
  `timesync_beta_initial`                 `0.05`
  `timesync_beta_final`                  `0.003`
  `convergence_window`                     `500`
  `max_consecutive_high_deviation`          `10`
  `max_consecutive_high_rtt`                `10`
  `system_time_rate`                       `1.0`

This establishes that MAVLink TIMESYNC mode was configured at 10 Hz.
Configuration alone does not prove measurement-time synchronization.

One approximately 116.899-second observation contained 1,170 samples:

-   RTT minimum: 1.505 ms
-   RTT median: 3.713 ms
-   RTT P95: 4.893 ms
-   RTT maximum: 22.758 ms
-   Estimated offset initial: `1,793,020,136,218,384,384 ns`
-   Estimated offset final: `1,793,020,136,359,834,624 ns`
-   Offset change: `+141.450 ms`
-   Linear trend: approximately `+1,209.65 ppm`
-   Regression R²: `0.9999994`
-   Residual standard deviation: `0.0308 ms`

RTT is a round-trip communication measurement. It is not synchronization
accuracy, exposure timing, one-way latency or camera--IMU alignment
error. RTT/2 must not be substituted for alignment error.

### 7.4 MAVROS implementation semantics

MAVROS source at tag 2.16.0 was inspected. Its estimated offset
convention is:

`estimated_offset_ns = Jetson clock − FCU clock`

Therefore:

`Jetson time ≈ FCU time + estimated_offset`

The `remote_timestamp_ns` is the FCU timestamp from the TIMESYNC
response. MAVROS estimates the offset under an approximately symmetric
round-trip assumption.

This supports interpretation of the offset sign. It does not validate
physical D455 exposure time or Strix IMU measurement time.

### 7.5 ArduPilot identity and source qualification

MAVROS vehicle information reported:

-   System ID: 1
-   Component ID: 1
-   Autopilot type: `MAV_AUTOPILOT_ARDUPILOTMEGA`
-   Vehicle type: quadrotor
-   Flight mode at inspection: `STABILIZE`
-   Flight software version decoded as ArduPilot 4.6.1
-   Custom version field decoded as `8bc19575`

Inspected ArduPilot source commit:

`16523cdf28cd133f72329664a8f4356b42f8a0c1`

The inspected source showed RAW_IMU and HIGHRES_IMU using
`AP_HAL::micros64()` and TIMESYNC handling using FCU elapsed-time
microseconds, with UART receive-time refinement where available.

**Qualification:** This source commit was not confirmed as the exact
source revision of the installed flight-controller binary. It supports
implementation-level interpretation but does not prove exact deployed
source identity.

### 7.6 Concurrent camera metadata and FCU TIMESYNC capture

Exact recorded command:

``` bash
timeout --signal=INT --kill-after=10s 120s \
ros2 bag record \
-o ~/d455_fcu_sync_$(date +%Y%m%d_%H%M%S) \
/camera/camera/color/metadata \
/camera/camera/depth/metadata \
/uas1/mavros/timesync_status
```

Capture directory:

`~/d455_fcu_sync_20261026_224035`

Capture details:

-   Duration: approximately 118.096884512 s
-   Date/time: 26 October 2026, approximately 22:40:37--22:42:35
-   Total messages: 4,712

  Topic                       Messages
  ------------------------ -----------
  D455 color metadata            1,765
  D455 depth metadata            1,765
  MAVROS TIMESYNC status         1,182
  **Total**                  **4,712**

Camera results:

-   RGB and depth each contained 1,765 records.
-   Both streams operated at approximately 14.996 Hz.
-   Frame timestamps were monotonic.
-   RGB median frame timestamp to ROS bag timestamp difference:
    60.802304 ms.
-   RGB P95 difference: 60.943104 ms.
-   Depth median difference: 62.450176 ms.
-   Depth P95 difference: 62.571008 ms.
-   RGB/depth median difference: approximately 1.648 ms.

These are frame-timestamp-to-bag-reception differences, not
exposure-to-host latency. The RGB/depth difference is not a physical
RGB/depth exposure offset.

TIMESYNC results:

-   1,182 records; approximately 10.008 Hz.
-   RTT minimum: 1.7055 ms.
-   RTT median: 3.5564 ms.
-   RTT P95: 4.9029 ms.
-   RTT maximum: 5.6452 ms.
-   Estimated offset first-to-last change: approximately +142.451456 ms.
-   Estimated offset trend: approximately +1,205.9893 ppm.
-   Observed offset change: approximately +143.409288 ms.
-   Observed trend: approximately +1,205.8841 ppm.
-   Residual P95 around 0.908 ms for the observed trend.
-   Linear-fit residual P95 around 0.0187 ms.

A prior independent 120-second TIMESYNC capture showed approximately
+1,209.65 ppm. This repeatability supports characterization of the
observed FCU--Jetson TIMESYNC estimate. It does not establish a
camera-to-FCU exposure-time mapping.

### 7.7 Invalid preliminary camera--FCU offset

An earlier preliminary calculation produced:

-   RGB: approximately −58.819584 ms
-   Depth: approximately −60.452096 ms

These values compared a camera frame-event timestamp with an FCU clock
value sampled at ROS bag reception time. The compared events were not
the same physical instant. The approximately 60 ms difference is
consistent with the measured frame-timestamp-to-bag-reception delay.

**Do not report these values as a calibrated camera--FCU offset.**

### 7.8 B-R05 item dispositions

  -------------------------------------------------------------------------------------
  Item              Subject            Disposition       Evidence-based reason
  ----------------- ------------------ ----------------- ------------------------------
  B-R05.1           Camera             **PARTIAL**       Frame timestamp and Global
                    exposure-to-host                     Time metadata available;
                    relationship                         exposure midpoint and duration
                                                         unavailable through tested
                                                         interface

  B-R05.2           Camera-to-FCU      **PARTIAL**       FCU--Jetson TIMESYNC
                    measurement-time                     characterised; camera
                    offset/drift                         exposure-to-FCU
                                                         measurement-time mapping not
                                                         established

  B-R05.3           Camera--IMU        **NOT             Concurrent bag omitted
                    alignment accuracy QUANTIFIABLE /    `/uas1/mavros/imu/data_raw`;
                    in milliseconds    OPEN**            no concurrent IMU measurement
                                                         stream was available for valid
                                                         camera--IMU residual
                                                         calculation

  B-R05.4           Physical           **PARTIAL /       USB-only and software clock
                    camera--IMU        UNVERIFIED**      sync do not prove physical
                    synchronization                      exposure-to-IMU
                    accuracy                             synchronization; no verified
                                                         common physical trigger or
                                                         measured alignment error was
                                                         demonstrated
  -------------------------------------------------------------------------------------

The `/uas1/mavros/cam_imu_sync/cam_imu_stamp` topic used
`mavros_msgs/msg/CamIMUStamp`, containing `frame_stamp` and
`frame_seq_id`. No message was observed during the recorded echo
inspection. The message type itself does not contain an IMU timestamp or
synchronization error. Lack of observed topic output does not prove all
possible internal MAVLink trigger handling is absent; it means no
physical synchronization evidence was demonstrated through that
observation.

The `/uas1/mavros/time_reference` topic produced no observed message
during inspection. It relates to incoming MAVLink SYSTEM_TIME, not
MAVLink TIMESYNC. Its lack of output does not prove TIMESYNC failure.

### 7.9 B-R05 conclusion

B-R05 materially improved the evidence base:

-   D455 metadata fields and tested timestamp semantics were identified.
-   Missing exposure midpoint/duration fields were recorded for the
    tested D455 interface.
-   MAVROS TIMESYNC configuration and RTT/offset trends were quantified.
-   TIMESYNC offset sign convention was checked against MAVROS
    implementation.
-   ArduPilot vehicle identity and reported firmware version were
    obtained.
-   A concurrent camera-metadata and FCU-TIMESYNC bag was captured and
    analysed.

However, the capture omitted the raw Strix IMU measurement stream. No
valid camera--IMU measurement-time residual distribution can therefore
be calculated from that bag. FCU--Jetson TIMESYNC trend is not
camera--IMU synchronization accuracy.

B-R05 is investigated but not closed.

## 8. E2 remaining PARTIAL entries --- SM-C calibration

### 8.1 C-R05 --- Physical sensor-to-body coordinate calibration

**Assessment: PARTIAL.**

The physical mounting orientation and frame/axis conventions have
already been established. This includes the camera optical-frame
convention and the agreed relationship of camera and IMU references to
the body frame. Do not reopen or describe this completed convention work
as pending.

The remaining acceptance question is whether numerical physical
sensor-to-body transform values and their measurement/validation records
are sufficient for the physical calibration claim. A documented
convention, mounting description or connected TF tree is not
automatically equivalent to an independently validated numerical
transform.

The available SM-E evidence summary does not provide a complete
numerical transform table and independent validation results for every
physical sensor-to-body transform. Therefore C-R05 remains PARTIAL
rather than being upgraded based on convention documentation alone.

### 8.2 C-R06 --- Camera--IMU spatial extrinsics

**Assessment: PARTIAL.**

Coordinate conventions and frame relationships are established. The
remaining evidence question is the complete camera-to-IMU rigid
transform, including:

-   Relative rotation.
-   Relative translation.
-   Physical reference points of camera and IMU sensing elements.
-   Calibration method and measurement uncertainty.
-   Independent validation against the accepted transform.

Conceptually:

`T_camera_imu = [ R_camera_imu  t_camera_imu ; 0  1 ]`

A valid transform must be based on the actual sensor reference frames.
The board centre must not be assumed to be the IMU sensing origin
without evidence.

SM-E does not invent transform values or infer acceptance from frame
naming. Until numerical transform and validation evidence are explicitly
supported by the calibration record, C-R06 remains PARTIAL.

## 9. E2 assessment matrix summary

  -----------------------------------------------------------------------
  Requirement group /     Result                  Notes
  item                                            
  ----------------------- ----------------------- -----------------------
  Requirements assessed   24 total                Consolidated E2 matrix

  PASS                    20                      Demonstrated within
                                                  documented scopes

  PARTIAL                 4                       B-R04, B-R05, C-R05,
                                                  C-R06

  FAIL                    0                       No assessed requirement
                                                  recorded as failed

  NOT TESTED              0                       All 24 entries received
                                                  an assessment state

  B-R04                   PARTIAL                 Clock relationship
                                                  characterised;
                                                  measurement-time
                                                  mapping not accepted

  B-R05                   PARTIAL                 Timing evidence
                                                  improved; physical
                                                  camera--IMU alignment
                                                  not demonstrated

  C-R05                   PARTIAL                 Frame/axis conventions
                                                  established; numerical
                                                  physical transform
                                                  acceptance remains
                                                  limited

  C-R06                   PARTIAL                 Camera--IMU numerical
                                                  extrinsic validation
                                                  remains limited
  -----------------------------------------------------------------------

The 20 PASS entries remain accepted only within their documented scopes.
In particular:

-   D2 recovery is not flight-level estimator or FCU fallback
    validation.
-   D3 replay is CSV-level, not image-payload reconstruction or ROS
    topic playback.
-   RGB--Depth association is not physical camera--IMU synchronization.
-   Successful topic/node inspection is not a substitute for
    measurement-time calibration.

## 10. E3 --- Final Baseline & Acceptance

### 10.1 Objective

E3 consolidates E1 findings and E2 assessment into one controlled
subsystem disposition. It records the accepted baseline, completed
software verification, remaining physical calibration dependencies,
evidence limitations, scope exclusions and final acceptance decision.

### 10.2 Accepted baseline

The following V1 Sensor Management software configuration is accepted:

-   NVIDIA Jetson Orin NX.
-   Intel RealSense D455.
-   ZeroDrag Strix R0.1 / H7.
-   Ubuntu 22.04.
-   ROS 2 Humble.
-   ArduPilot reported as version 4.6.1 by MAVROS vehicle information.
-   USB-only physical sensor/FCU connectivity.

Exact deployed package lockfile, application commit and installed
ArduPilot source revision are not established by the available
acceptance evidence.

### 10.3 Accepted completed work

Accepted as completed within documented scopes:

-   SM-A software acquisition and interface work.
-   SM-B timestamp provenance and software timing investigation.
-   SM-C software calibration and documented frame/axis convention work.
-   SM-D1 sensor health monitoring.
-   SM-D2 fault/recovery verification within recorded scope.
-   SM-D3 CSV-level data integrity, replay repeatability and
    fault-injection verification.
-   E1 cross-workstream consistency review.
-   E2 requirement assessment.
-   E3 baseline and acceptance disposition.

### 10.4 Open dependencies

  -------------------------------------------------------------------------------------
  ID                Dependency /       State             Closure evidence required
                    limitation                           
  ----------------- ------------------ ----------------- ------------------------------
  B-R04             Camera--IMU clock  PARTIAL           Defensible measurement-time
                    relationship                         clock relationship with
                                                         timestamp semantics and
                                                         uncertainty

  B-R05.1           D455 exposure      PARTIAL           Exposure midpoint/duration
                    timestamp                            evidence or explicitly
                    provenance                           justified alternative
                                                         measurement-time model

  B-R05.2           Camera-to-FCU      PARTIAL           Camera measurement event
                    measurement-time                     mapped to FCU time without
                    mapping                              substituting bag reception
                                                         time

  B-R05.3           Camera--IMU        OPEN / NOT        Concurrent capture with camera
                    alignment          QUANTIFIABLE      metadata and
                    residuals                            `/uas1/mavros/imu/data_raw`,
                                                         with valid timestamp semantics

  B-R05.4           Physical           UNVERIFIED        Defensible physical
                    camera--IMU                          acquisition-time alignment
                    synchronization                      evidence within approved
                                                         system tolerances

  C-R05             Numerical physical PARTIAL           Existing calibration record
                    sensor-to-body                       with numerical transforms and
                    transforms                           adequate validation

  C-R06             Numerical          PARTIAL           Numerical rotation/translation
                    camera--IMU                          and independent validation
                    spatial extrinsics                   evidence
  -------------------------------------------------------------------------------------

The project approved a targeted next timing checkpoint: a concurrent
capture containing D455 RGB metadata, D455 depth metadata,
`/uas1/mavros/imu/data_raw`, `/uas1/mavros/timesync_status`, and host
receive timestamps where available.

Analysis must keep measurement timestamps separate from arrival
timestamps. Median, P95 and maximum residuals may be reported only if
timestamp semantics make the comparison valid. This checkpoint does not
change the V1 USB-only architecture and does not authorize additional
wiring.

### 10.5 Scope boundaries

1.  **D3 replay:** CSV-level replay and integrity verification only; not
    image-payload reconstruction or ROS topic playback.
2.  **D2 recovery:** Completed within documented test scope; not
    flight-level fault tolerance, estimator continuity or FCU fallback.
3.  **Timing:** Host callback/receive differences, TIMESYNC RTT and
    estimated FCU--Jetson offset are not physical camera exposure-to-IMU
    alignment accuracy.
4.  **Camera metadata:** The tested D455/firmware/SDK interface did not
    expose exposure midpoint and exposure duration in the inspected
    records. Do not generalize beyond the tested configuration.
5.  **Coordinate frames:** Frame and axis conventions are established.
    Do not reopen that work. Numerical transform validation remains a
    separate evidence question.
6.  **Firmware source:** The inspected ArduPilot source commit is not
    confirmed as the exact source revision of the installed binary.
7.  **Flight readiness:** SM-E acceptance is not a declaration that
    GPS-denied autonomy, VIO/SLAM, guidance, navigation, control or
    flight safety is flight-qualified.

### 10.6 Final acceptance decision

**CONDITIONALLY ACCEPTED --- SOFTWARE BASELINE ACCEPTED; PHYSICAL
CALIBRATION DEPENDENCIES OPEN.**

Rationale:

-   Software implementation and documented verification results are
    accepted within their defined scopes.
-   Authoritative hardware baseline is corrected to Jetson Orin NX, D455
    and Strix R0.1/H7.
-   Cross-workstream review is complete and corrected.
-   The 24-entry assessment contains 20 PASS, 4 PARTIAL, 0 FAIL and 0
    NOT TESTED.
-   Remaining PARTIAL items are specific and evidence-based; they do not
    require repeating all software work.
-   Camera--IMU measurement-time synchronization and numerical physical
    calibration/extrinsic validation are not sufficiently demonstrated
    for unconditional physical acceptance.

This disposition applies to the documented software baseline and
completed verification scopes. It must not be represented as
unconditional acceptance of physical camera--IMU synchronization or full
sensor spatial calibration.

## 11. Approved continuation after SM-E

SM-E E1, E2 and E3 remain closed. Follow-up work belongs to the relevant
source workstreams, not to reopening SM-E.

### 11.1 Timing continuation

Approved next checkpoint: **B-R05.3 --- concurrent camera--IMU
measurement capture**, including:

-   D455 RGB metadata.
-   D455 depth metadata.
-   `/uas1/mavros/imu/data_raw`.
-   `/uas1/mavros/timesync_status`.
-   Host receive timestamps where available.

Analysis requirements:

-   Preserve original measurement timestamps.
-   Preserve host receive/callback timestamps separately.
-   Document clock domains and timestamp semantics.
-   Do not treat frame-readout timestamps as exposure-midpoint
    timestamps.
-   Do not use TIMESYNC RTT/2 as alignment error.
-   Calculate median, P95 and maximum residual only when a valid
    event-time comparison is supported.

After that evidence, reassess B-R05.4 and then revisit B-R04. No
physical sync wiring is added to V1.

### 11.2 Spatial calibration continuation

Use existing SM-C calibration records. Do not repeat established
frame/axis convention work. Review only numerical transform and
independent validation evidence needed to close C-R05 and C-R06.

### 11.3 SM-E change control

Update SM-E only if:

-   New source-workstream evidence changes one of the four PARTIAL
    assessments.
-   A new configuration or firmware baseline is adopted.
-   A contradiction is discovered in accepted evidence.
-   Requirement definitions or acceptance thresholds change.

Otherwise retain this acceptance record as the controlled baseline.

## 12. Evidence traceability and command provenance

### 12.1 Exact recorded concurrent-capture command

The following command is preserved in the project record:

``` bash
timeout --signal=INT --kill-after=10s 120s \
ros2 bag record \
-o ~/d455_fcu_sync_$(date +%Y%m%d_%H%M%S) \
/camera/camera/color/metadata \
/camera/camera/depth/metadata \
/uas1/mavros/timesync_status
```

It recorded camera metadata and TIMESYNC status. It did **not** record
`/uas1/mavros/imu/data_raw`. That omission is the specific reason
B-R05.3 remains unquantifiable from this capture.

### 12.2 Recorded vehicle-information command

``` bash
ros2 service call /uas1/mavros/vehicle_info_get mavros_msgs/srv/VehicleInfoGet "{sysid: 0, compid: 0, get_all: false}"
```

It returned ArduPilot autopilot identity and a flight software version
decoded as 4.6.1.

### 12.3 Command provenance policy

This document includes only invocations explicitly preserved as recorded
commands in the current evidence record. It does not claim that every
ROS 2 inspection command mentioned in earlier explanations was
historically executed verbatim.

For future evidence packages, preserve:

-   Exact command line and working directory.
-   Start/end time.
-   Device serial and firmware.
-   ROS distribution and package versions.
-   Topic list, message types and QoS observations.
-   Bag metadata and message counts.
-   Analysis script revision and outputs.
-   Clear distinction between measured and inferred values.

## 13. Final engineering summary

SM-E has completed its role as the integrated Sensor Management
acceptance gate. It established a corrected and traceable V1 baseline,
reconciled evidence from SM-A through SM-D, corrected outdated findings,
assessed 24 requirement entries and issued a conditional acceptance
decision.

The outcome is not that every physical dependency has been closed. The
outcome is that the software baseline is accepted within its documented
scopes, while remaining physical timing and numerical calibration
dependencies are explicitly identified and bounded.

**Final status: E1 CLOSED · E2 CLOSED · E3 CLOSED · SOFTWARE BASELINE
ACCEPTED · PHYSICAL CALIBRATION DEPENDENCIES OPEN.**


---

## 14. Command execution record supporting SM-E

This appendix restores the terminal commands that are preserved in the project workstream records and that supplied evidence reviewed by SM-E. SM-E is an acceptance activity: E1–E3 consolidate and assess the outputs of SM-A–SM-D. Therefore, some commands below were executed during the source workstreams and their outputs were subsequently used as SM-E evidence; they were not necessarily re-executed during the E1/E2/E3 review itself.

### 14.1 Laptop-side source validation — timing package

**Purpose:** Verify syntax of the existing timing scripts and inspect whether a Strix-to-ROS 2 IMU publisher path was already present.

**Recorded command — Python syntax validation:**

```bash
cd /mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL/ros_WS/src/sensor_node && python3 -m py_compile sensor_node/timing/strix_timing.py sensor_node/timing/realsense_timing.py sensor_node/timing/concurrent_sensor_logger.py sensor_node/timing/analyze_sensor_timing.py
```

**Recorded command — source-path inspection:**

```bash
cd /mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL/ros_WS/src

grep -RInE --include='*.py' 'create_publisher|sensor_msgs.msg import Imu|RAW_IMU|mavlink_connection' sensor_node
```

### 14.2 Jetson-side hardware and ROS interface inspection

**Purpose:** Verify the serial device enumeration and identify the active camera/MAVROS/IMU topic path.

**Recorded command — serial device inventory:**

```bash
ls -l /dev/serial/by-id/
```

**Recorded command — relevant ROS topics:**

```bash
ros2 topic list | grep -E 'camera|imu|mavros'
```

**Recorded command — raw Strix IMU publisher details:**

```bash
ros2 topic info -v /uas1/mavros/imu/data_raw
```

The correct raw IMU topic established by this inspection is `/uas1/mavros/imu/data_raw`. The earlier `/sensor/imu` reference was not the correct topic for the current MAVROS path.

### 14.3 MAVROS timing configuration inspection

**Purpose:** Capture the actual TIMESYNC configuration rather than infer it from a parent namespace.

**Recorded command:**

```bash
ros2 param dump /uas1/mavros/time
```

The resulting parameter evidence included `timesync_mode`, `timesync_rate`, alpha/beta coefficients, `convergence_window`, RTT/deviation thresholds, `system_time_rate`, and `time_ref_source`.

### 14.4 RealSense camera node configuration and graph inspection

**Purpose:** Inspect the running camera node's TF-related configuration and its own published interfaces.

**Recorded command — camera parameters:**

```bash
ros2 param dump /camera/camera
```

**Recorded command — camera node interfaces:**

```bash
ros2 node info /camera/camera
```

The parameter inspection covered the relevant camera frame and TF settings, including `base_frame_id`, `camera_name`, `tf_prefix`, `publish_tf`, and `tf_publish_rate`. The node inspection was used to identify the camera node's publishers and interfaces.

### 14.5 Flight-controller identity inspection

**Purpose:** Retrieve MAVROS vehicle information to establish the connected autopilot identity and reported firmware version.

**Recorded service invocation:**

```bash
ros2 service call /uas1/mavros/vehicle_info_get mavros_msgs/srv/VehicleInfoGet "{sysid: 0, compid: 0, get_all: false}"
```

The returned information identified ArduPilot (`MAV_AUTOPILOT_ARDUPILOTMEGA`) and reported a flight software version decoded as 4.6.1. The custom version field decoded to `8bc19575`; this is not treated as a verified full Git commit.

### 14.6 Concurrent camera metadata and FCU TIMESYNC capture

**Purpose:** Record D455 color/depth metadata and MAVROS TIMESYNC status in one ROS bag for concurrent clock-behaviour analysis.

**Exact recorded command:**

```bash
timeout --signal=INT --kill-after=10s 120s \
ros2 bag record \
-o ~/d455_fcu_sync_$(date +%Y%m%d_%H%M%S) \
/camera/camera/color/metadata \
/camera/camera/depth/metadata \
/uas1/mavros/timesync_status
```

**Recorded output location:**

```text
~/d455_fcu_sync_20261026_224035
```

**Important evidence limitation:** This exact capture command did not include `/uas1/mavros/imu/data_raw`. Consequently, this bag cannot produce a concurrent camera–IMU measurement-time residual distribution. This omission is the direct reason B-R05.3 remains NOT QUANTIFIABLE / OPEN. Do not silently add the IMU topic to the historical command and then describe the modified command as the one already executed.

### 14.7 Command-to-evidence traceability

| Command / operation | Evidence contribution | SM-E use |
|---|---|---|
| Python `py_compile` timing scripts | Syntax validation of timing package | E1 context for timing software baseline |
| `grep -RInE ... sensor_node` | Source-level inspection of publisher/MAVLink path | E1 acquisition-path consistency |
| `ls -l /dev/serial/by-id/` | USB serial device enumeration | E1 hardware/interface baseline |
| `ros2 topic list \| grep -E ...` | Runtime topic inventory | E1 acquisition interface review |
| `ros2 topic info -v /uas1/mavros/imu/data_raw` | Raw IMU publisher/message/QoS inspection | E1 SM-A/SM-B interface relationship |
| `ros2 param dump /uas1/mavros/time` | Actual MAVROS TIMESYNC configuration | E1/E2 B-R04/B-R05 evidence |
| `ros2 param dump /camera/camera` | RealSense frame/TF configuration | E1 SM-C frame/interface consistency |
| `ros2 node info /camera/camera` | Camera node publishers and interfaces | E1 acquisition/TF consistency |
| MAVROS `vehicle_info_get` service call | Autopilot identity and reported firmware version | E1 hardware/software baseline |
| `ros2 bag record ... metadata ... timesync_status` | Concurrent camera metadata and FCU TIMESYNC dataset | E2 B-R05 assessment; identifies missing IMU stream |

### 14.8 Historical command versus proposed follow-up command

The historical capture in §14.6 omitted the raw IMU stream. The approved follow-up checkpoint requires a new concurrent capture containing:

- `/camera/camera/color/metadata`
- `/camera/camera/depth/metadata`
- `/uas1/mavros/imu/data_raw`
- `/uas1/mavros/timesync_status`

The follow-up is a **future/approved capture requirement**, not a historical command. Its exact terminal invocation must be recorded when it is actually executed. The V1 USB-only architecture remains unchanged.

### 14.9 Command provenance and reproducibility note

The commands above are included because their invocations are explicitly preserved in the project records. Other activities—such as direct C++ RealSense SDK metadata inspection, MAVROS source/disassembly analysis, CSV timing regression, D2 fault/recovery checks and D3 replay/fault-injection analysis—are documented as evidence activities, but their exact original terminal invocations are not all available in the accessible records. They are therefore not reconstructed or presented here as historical commands.

For future evidence captures, retain the exact command, working directory, start/end time, device serial/firmware, ROS distribution/package versions, topic list/message types, QoS, bag metadata, analysis-script revision and generated outputs.