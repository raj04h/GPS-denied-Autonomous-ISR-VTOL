# SM-D --- Sensor Health & Data Integrity

**Project:** Autonomous AI / Sensor Management\
**Workstream:** SM-D\
**Subtasks:** D1 --- Sensor Health Monitoring; D2 --- Fault & Recovery
Validation; D3 --- Data Integrity & Offline Replay\
**Status:** Completed within documented scope\
**Baseline:** Ubuntu, ROS 2 Humble, NVIDIA Jetson Orin NX

------------------------------------------------------------------------

## 1. Purpose and scope

SM-D establishes whether the monitored sensor streams are operationally
healthy and whether recorded sensor metadata can be checked and analysed
offline.

SM-D consumes interfaces established by the acquisition workstream. It
does not replace sensor acquisition, physical synchronization, geometric
calibration, VIO/SLAM, or flight-controller fault management.

  -----------------------------------------------------------------------
  ID                      Subtask                 Responsibility
  ----------------------- ----------------------- -----------------------
  D1                      Sensor Health           Monitor availability,
                          Monitoring              message rates, stale
                                                  data, message gaps,
                                                  timestamp anomalies and
                                                  publish health status.

  D2                      Fault & Recovery        Verify controlled
                          Validation              stream interruption,
                                                  fault isolation,
                                                  health-state reporting
                                                  and recovery
                                                  classification.

  D3                      Data Integrity &        Validate CSV-level
                          Offline Replay          dataset integrity,
                                                  timestamp consistency,
                                                  malformed/incomplete
                                                  input handling and
                                                  repeatable offline
                                                  analysis.
  -----------------------------------------------------------------------

### 1.1 Questions addressed

1.  Are the expected RGB, Depth and IMU streams arriving?
2.  Are observed message rates consistent with configured minimum rates?
3.  Does the monitor identify stale data and unusually large arrival
    gaps?
4.  Are timestamp regressions detected?
5.  Is health state exposed through a ROS 2 interface?
6.  During camera interruption, are affected camera streams marked stale
    without incorrectly declaring the IMU faulty?
7.  After restoration, do the health states return to normal?
8.  Can recorded sensor metadata be checked and analysed offline
    repeatably?

### 1.2 Scope exclusions

SM-D does **not** establish:

-   Physical RGB--Depth or camera--IMU synchronization.
-   Camera intrinsics, depth scale, physical extrinsics or
    sensor-to-body transforms.
-   VIO/SLAM continuity during sensor interruption.
-   Estimator fallback or flight-controller degraded-mode behaviour.
-   Autonomous flight fault tolerance or flight readiness.
-   Full ROS 2 bag playback or reconstruction of original RGB/Depth
    image payloads.

------------------------------------------------------------------------

## 2. System and interface context

### 2.1 Hardware/software baseline

-   Compute platform: NVIDIA Jetson Orin NX.
-   Camera: Intel RealSense D455.
-   Flight controller: ZeroDrag Strix R0.1.
-   Operating environment: Ubuntu.
-   Middleware: ROS 2 Humble.

### 2.2 Monitored ROS 2 interfaces

  -----------------------------------------------------------------------------------------
  Stream                  Topic                                   Message type
  ----------------------- --------------------------------------- -------------------------
  RGB                     `/camera/camera/color/image_raw`        `sensor_msgs/msg/Image`

  Depth                   `/camera/camera/depth/image_rect_raw`   `sensor_msgs/msg/Image`

  IMU                     `/uas1/mavros/imu/data_raw`             `sensor_msgs/msg/Imu`

  Health report           `/sensor_management/health`             `std_msgs/msg/String`
                                                                  carrying JSON
  -----------------------------------------------------------------------------------------

**IMU topic provenance:** Earlier acquisition-source records identify
`/sensor/imu` for a custom IMU publisher. Later health-monitor/runtime
records identify `/uas1/mavros/imu/data_raw`. These are separate
interfaces and must not be treated as interchangeable. This document
records the topic used in the SM-D health-monitor/runtime evidence.

### 2.3 Existing implementation reused

Reviewed implementation:

``` text
ros_WS/src/sensor_node/sensor_node/health/sensor_health_monitor.py
```

The existing monitor was audited and reused. A duplicate health-monitor
subsystem was not created.

Reviewed monitoring responsibilities:

-   Per-stream availability.
-   Observed message rate and configured minimum-rate checks.
-   Last-message age.
-   Maximum arrival gap and recent maximum arrival gap.
-   Estimated missing-message count.
-   Source timestamp validity and timestamp-regression checks.
-   Per-stream and aggregate health status.
-   JSON health publication.

Health is published on `/sensor_management/health` as
`std_msgs/msg/String`.

------------------------------------------------------------------------

## 3. Commands and evidence conventions

The project records preserve topic names, implementation path, runtime
observations, parameter value, regression summary and dataset artifacts.
They do not preserve every original shell command or the exact original
pytest invocation.

Accordingly:

-   Commands below marked as inspection/reproduction commands are useful
    for inspecting the documented interfaces or reproducing read-only
    observations.
-   They are **not asserted to be the exact commands historically
    executed**.
-   The original pytest invocation and exact D3 script command must be
    recovered from repository/test records before being labelled
    historical.
-   No command below implies that tests were re-run while preparing this
    document.

### 3.1 ROS 2 environment setup examples

``` bash
source /opt/ros/humble/setup.bash
```

If the workspace has been built and the overlay exists:

``` bash
cd ~/Autonomous-ISR-VTOL/ros_WS
source install/setup.bash
```

### 3.2 Read-only ROS 2 interface inspection

``` bash
ros2 topic list
```

``` bash
ros2 topic info /camera/camera/color/image_raw
ros2 topic info /camera/camera/depth/image_rect_raw
ros2 topic info /uas1/mavros/imu/data_raw
ros2 topic info /sensor_management/health
```

Inspect the health payload:

``` bash
ros2 topic echo /sensor_management/health
```

Inspect observed topic rates:

``` bash
ros2 topic hz /camera/camera/color/image_raw
ros2 topic hz /camera/camera/depth/image_rect_raw
ros2 topic hz /uas1/mavros/imu/data_raw
```

These are diagnostic/reproduction commands. The numerical results in
this document are from the recorded project evidence, not from a new
execution for this report.

------------------------------------------------------------------------

## 4. D1 --- Sensor Health Monitoring

### 4.1 Objective

D1 establishes that the existing health monitor can observe the expected
sensor streams, evaluate their operational health and publish a
consolidated health report.

The objective is not merely to confirm that ROS 2 topics exist. The
monitor also evaluates whether data continues to arrive at an acceptable
rate and whether the latest data is sufficiently recent.

### 4.2 Implementation review

The existing `sensor_health_monitor.py` implementation was reviewed for:

1.  RGB, Depth and IMU subscriptions.
2.  Message-arrival accounting.
3.  Observed-rate calculation.
4.  Minimum-rate evaluation.
5.  Last-message age.
6.  Maximum message-arrival gap.
7.  Recent arrival-gap monitoring.
8.  Estimated missing-message count.
9.  Source timestamp validity.
10. Timestamp-regression detection.
11. Per-stream health classification.
12. Aggregate health reporting.

The monitor consumes incoming sensor streams and maintains health
information. The health output is a separate diagnostic interface, not a
replacement for the sensor data topics.

### 4.3 Configured rates and minimum thresholds

  Stream     Expected rate   Minimum threshold
  -------- --------------- -------------------
  RGB                15 Hz               13 Hz
  Depth              15 Hz             12.5 Hz
  IMU                50 Hz               45 Hz

These values are the monitoring configuration used for the recorded D1
observations. They are not physical synchronization requirements.

### 4.4 Recorded runtime monitoring snapshot

  Metric                                 RGB        Depth        IMU
  ------------------------------- ---------- ------------ ----------
  Total messages                      20,870       20,130     70,915
  Observed rate                     14.78 Hz     13.16 Hz   49.92 Hz
  Recent maximum gap                133.7 ms     200.3 ms    32.7 ms
  Cumulative maximum gap            334.5 ms   1,001.6 ms    43.1 ms
  Last-message age                     57 ms        54 ms       1 ms
  Estimated missing messages             438        1,178          2
  Recent timestamp regressions             0            0          0
  Latest source timestamp valid          Yes          Yes        Yes
  Recorded monitor status            HEALTHY      HEALTHY    HEALTHY

### 4.5 Interpretation

-   All three streams were classified `HEALTHY` in the recorded
    snapshot.
-   RGB and IMU observed rates were above their configured minimum
    thresholds.
-   Depth was above its configured minimum threshold in the recorded
    snapshot.
-   The recent maximum Depth gap was 200.3 ms. Against the earlier 210
    ms gap threshold, this left 9.7 ms of margin.
-   The cumulative maximum Depth gap was 1.0016 s. A cumulative
    historical maximum can remain high after recovery; it must not be
    confused with a current rolling-window health state.
-   Estimated missing-message counts are diagnostic estimates derived
    from observed timing/rate behaviour, not independently measured
    packet-loss counts.
-   Zero recent timestamp regressions means no backwards
    source-timestamp movement was observed in that snapshot. It does not
    prove cross-sensor synchronization.

### 4.6 D1 command references

The exact original launch command is not retained in the available SM-D
evidence. The following are read-only inspection examples:

``` bash
ros2 topic list
ros2 topic echo /sensor_management/health
```

``` bash
ros2 topic hz /camera/camera/color/image_raw
ros2 topic hz /camera/camera/depth/image_rect_raw
ros2 topic hz /uas1/mavros/imu/data_raw
```

Implementation reviewed:

``` text
ros_WS/src/sensor_node/sensor_node/health/sensor_health_monitor.py
```

### 4.7 D1 outcome

**D1 --- Sensor Health Monitoring: COMPLETED / DEMONSTRATED**

The existing health monitor was reviewed and reused. Its monitoring
responsibilities, sensor interfaces, rate thresholds and JSON
health-reporting interface were identified. Recorded runtime monitoring
values showed all three monitored streams classified as `HEALTHY` in
that session.

This establishes the monitor's recorded classification for that session.
It does not establish calibration accuracy, physical synchronization,
navigation performance or flight safety.

------------------------------------------------------------------------

## 5. D2 --- Fault & Recovery Validation

### 5.1 Objective

D2 validates the existing health monitor under a controlled
camera-stream interruption and after restoration.

The checks were:

1.  Detect interruption/stale state for affected camera streams.
2.  Preserve the independent health classification of the IMU stream.
3.  Publish per-stream and aggregate health states.
4.  Detect restoration of camera streams.
5.  Confirm health states return to normal after recovery.
6.  Run the available automated regression suite.

D2 reused the D1 monitor; it did not introduce a separate
fault-monitoring implementation.

### 5.2 Controlled interruption and recovery procedure

The documented validation sequence was:

1.  Observe normal RGB, Depth and IMU health.
2.  Conduct a controlled RealSense interruption.
3.  Observe the health report during interruption.
4.  Restore the RealSense stream.
5.  Observe the health report after restoration.
6.  Review the regression-test result.

**Command evidence limitation:** The records establish that a controlled
RealSense interruption and restoration were performed, but do not
preserve the exact original shell command used to interrupt/restart the
camera. This report records the procedure and observed result rather
than inventing a historical command.

Health observation topic:

``` text
/sensor_management/health
```

Read-only observation example:

``` bash
ros2 topic echo /sensor_management/health
```

### 5.3 Fault-detection results

During controlled camera interruption:

  Stream    During interruption
  --------- ---------------------
  RGB       `STALE`
  Depth     `STALE`
  IMU       `HEALTHY`
  Overall   `STALE`

This demonstrates that the monitor identified the interrupted camera
streams as stale while the IMU remained healthy during the same camera
interruption.

It demonstrates fault isolation for the tested camera interruption. It
does not demonstrate an independent IMU interruption test.

### 5.4 Recovery results

After RealSense restoration:

  Stream    After restoration
  --------- -------------------
  RGB       `HEALTHY`
  Depth     `HEALTHY`
  IMU       `HEALTHY`
  Overall   `HEALTHY`

Aggregate transition:

``` text
STALE -> HEALTHY
```

This demonstrates recovery classification after camera streams returned.

### 5.5 Depth maximum-arrival-gap threshold refinement

During D2, the Depth maximum-arrival-gap threshold was updated to:

``` text
0.35 seconds (350 ms)
```

The runtime parameter was subsequently confirmed as `0.35`.

This is a monitor classification threshold. It is not a statement that a
350 ms Depth outage is acceptable to a downstream VIO/SLAM estimator.
Downstream timing requirements were not qualified by this D2 test.

### 5.6 Regression testing

Recorded regression-test result:

  Result      Count
  --------- -------
  Passed         23
  Skipped         1
  Failed          0

The available project records preserve the result but not the exact
original pytest command or full test invocation. Do not substitute a
guessed command and label it as the historical invocation.

### 5.7 Recorded normal/recovered rates

  Stream     Observed normal/recovered rate
  -------- --------------------------------
  RGB                       13.57--14.58 Hz
  Depth                     13.17--13.37 Hz
  IMU                       49.93--49.95 Hz

### 5.8 D2 verification checklist

  -------------------------------------------------------------------------------------
  ID                Verification item   Status            Evidence / qualification
  ----------------- ------------------- ----------------- -----------------------------
  D2.01             Automated           PASS              23 passed, 1 skipped, 0
                    regression test                       failed

  D2.02             ROS-level camera    PASS              Controlled RealSense
                    interruption                          interruption recorded

  D2.03             Fault isolation     PASS              RGB/Depth stale while IMU
                                                          remained healthy

  D2.04             RGB interruption    PASS              RGB reported `STALE`
                    detection                             

  D2.05             Depth interruption  PASS              Depth reported `STALE`
                    detection                             

  D2.06             Independent IMU     NOT DEMONSTRATED  IMU was observed during
                    interruption                          camera interruption; it was
                                                          not independently interrupted

  D2.07             Post-restoration    PASS within       RGB, Depth and IMU all
                    state               observed scope    reported `HEALTHY` after
                                                          camera restoration

  D2.08             JSON health         PASS              Health state published on
                    reporting                             `/sensor_management/health`

  D2.09             Complete recorded   PARTIAL           Live observations exist, but
                    fault-to-recovery                     continuous recording did not
                    timeline                              retain the complete sequence

  D2.10             Persistent          NOT IMPLEMENTED   Persistent event logging is a
                    fault-event logger                    documented limitation

  D2.11             Automated           PASS              23 passed, 1 skipped, 0
                    regression suite                      failed

  D2.12             Original D2 scope   CLOSED            Closed within original
                    closure                               demonstrated scope; expanded
                                                          limitations remain visible
  -------------------------------------------------------------------------------------

### 5.9 D2 limitations

  -----------------------------------------------------------------------
  ID                      Limitation              Engineering impact
  ----------------------- ----------------------- -----------------------
  L1                      No persistent           Historical state
                          fault/recovery event    transitions are not
                          logger                  automatically retained
                                                  as a durable event
                                                  record.

  L2                      Continuous recording    A single complete
                          missed the full         machine-auditable
                          interruption/recovery   fault-to-recovery
                          sequence                timeline is
                                                  unavailable.

  L3                      No VIO/SLAM response    Estimator continuity
                          validation during       during camera loss
                          camera failure          remains unverified.

  L4                      No estimator or         Downstream
                          flight-controller       degraded-mode behaviour
                          fallback validation     remains unverified.

  L5                      Depth threshold is 350  The monitor threshold
                          ms                      has not been qualified
                                                  against downstream
                                                  estimator requirements.

  L6                      No long-duration        Sustained reliability
                          statistical             over extended operation
                          qualification           has not been
                                                  established.

  L7                      No flight-level         D2 does not establish
                          fault-tolerance         flight readiness or
                          qualification           autonomous fault
                                                  tolerance.
  -----------------------------------------------------------------------

### 5.10 D2 outcome

**D2 --- Fault & Recovery Validation: CLOSED WITHIN ORIGINAL SCOPE**

The controlled camera interruption and restoration were demonstrated.
The monitor reported RGB/Depth as `STALE`, kept the IMU `HEALTHY`, and
subsequently restored all three reported states to `HEALTHY`. The
recorded regression suite reported 23 passed, 1 skipped and 0 failed.

The closure does not imply independent IMU interruption testing,
persistent fault-event logging, full transition recording, estimator
continuity or flight-level fault tolerance. Those limitations remain
explicit.

------------------------------------------------------------------------

## 6. D3 --- Data Integrity & Offline Replay

### 6.1 Objective

D3 validates the integrity and repeatability of recorded sensor metadata
and the analysis workflow at the documented CSV level.

The work uses an existing dataset. A new sensor capture was not required
for the documented offline validation.

Responsibilities:

-   Dataset and file inventory.
-   RGB, Depth and IMU record accounting.
-   Missing-record checks.
-   Malformed and incomplete input handling.
-   Timestamp integrity analysis.
-   Offline CSV-level replay/analysis.
-   Repeatability checks.
-   Fault-injection checks.

### 6.2 Existing dataset

``` text
~/Autonomous-ISR-VTOL/data/concurrent_sensor_captures/20261026_212010/
```

Recorded artifacts:

``` text
20261026_212010/
├── rgb_timing.csv
├── depth_timing.csv
├── imu.csv
├── session_metadata.json
└── sm02b_association_10ms/
    ├── matched_pairs.csv
    ├── unmatched_frames.csv
    └── summary.json
```

### 6.3 Dataset inspection commands

These are read-only inspection/reproduction commands for the documented
dataset, not asserted to be the exact original D3 script invocations.

``` bash
cd ~/Autonomous-ISR-VTOL

ls -lh data/concurrent_sensor_captures/20261026_212010/
```

``` bash
ls -lh data/concurrent_sensor_captures/20261026_212010/sm02b_association_10ms/
```

``` bash
head -n 5 data/concurrent_sensor_captures/20261026_212010/rgb_timing.csv
head -n 5 data/concurrent_sensor_captures/20261026_212010/depth_timing.csv
head -n 5 data/concurrent_sensor_captures/20261026_212010/imu.csv
```

``` bash
cat data/concurrent_sensor_captures/20261026_212010/session_metadata.json
```

### 6.4 RGB--Depth software association evidence

The existing association output used a 10 ms matching tolerance.

  Metric                        Result
  --------------------------- --------
  Association tolerance          10 ms
  Accepted RGB--Depth pairs        821
  Unmatched RGB frames              15
  Unmatched Depth frames            44

Output artifacts:

``` text
sm02b_association_10ms/matched_pairs.csv
sm02b_association_10ms/unmatched_frames.csv
sm02b_association_10ms/summary.json
```

The recorded evidence reports pair accounting and timestamp checks as
validated for the dataset.

**Important:** This is software timestamp association on recorded data.
It does not prove hardware synchronization, exposure-time alignment or
equivalence of camera clock domains.

### 6.5 CSV-level integrity and replay validation

The later SM-D3 project consolidation records completion of:

-   CSV-level replay/analysis.
-   Repeatability checks.
-   Fault-injection checks.
-   Dataset integrity checks within the defined CSV-level scope.

Older synchronization-plan records showed these checks as pending. Those
older records are historical and superseded by the later D3 completion
record. The current D3 status follows the later consolidation.

The exact D3 replay script filename, command-line arguments and per-test
numeric outputs are not present in the retrieved evidence used to
prepare this document. They must be copied from the actual D3 report or
repository before being documented as exact historical commands/results.
No script name or invocation is fabricated here.

### 6.6 D3 scope limitation

D3 acceptance is limited to CSV-level metadata/event analysis. It does
**not** establish:

-   Reconstruction of original RGB image payloads.
-   Reconstruction of original Depth image payloads.
-   Full ROS 2 topic playback.
-   Full rosbag playback acceptance.
-   End-to-end VIO/SLAM replay.
-   Navigation performance under sensor faults.

### 6.7 D3 outcome

**D3 --- Data Integrity & Offline Replay: ACCEPTED WITHIN CSV-LEVEL
SCOPE**

The later project consolidation records completion of CSV-level
integrity checks, offline replay/analysis, repeatability and
fault-injection checks using the existing dataset. The accepted scope
remains limited to CSV-level processing and does not imply full
image-payload or ROS 2 playback.

------------------------------------------------------------------------

## 7. Consolidated SM-D verification matrix

  ------------------------------------------------------------------------------------------------------
  Workstream        Objective         Evidence                                         Status
  ----------------- ----------------- ------------------------------------------------ -----------------
  D1 --- Sensor     Monitor           Existing monitor reviewed/reused; runtime        COMPLETED /
  Health Monitoring availability,     metrics and JSON health interface recorded       DEMONSTRATED
                    rates, stale                                                       
                    data, gaps,                                                        
                    timestamps and                                                     
                    publish health                                                     
                    state                                                              

  D2 --- Fault &    Detect controlled RGB/Depth `STALE`, IMU `HEALTHY`, aggregate      CLOSED WITHIN
  Recovery          camera            `STALE`; all streams `HEALTHY` after             ORIGINAL SCOPE
  Validation        interruption and  restoration; regression 23/1/0                   
                    recovery                                                           

  D3 --- Data       Validate recorded Dataset inventory, association outputs,          ACCEPTED WITHIN
  Integrity &       CSV data and      CSV-level                                        CSV-LEVEL SCOPE
  Offline Replay    repeatable        integrity/replay/repeatability/fault-injection   
                    offline analysis  completion record                                
  ------------------------------------------------------------------------------------------------------

### 7.1 Evidence-backed results

-   D1 recorded rates: RGB 14.78 Hz, Depth 13.16 Hz, IMU 49.92 Hz.
-   D1 recorded status: all three streams `HEALTHY` in the cited
    monitoring snapshot.
-   D2 camera interruption: RGB and Depth `STALE`; IMU `HEALTHY`;
    overall `STALE`.
-   D2 after restoration: RGB, Depth and IMU `HEALTHY`; overall
    `HEALTHY`.
-   D2 regression: 23 passed, 1 skipped, 0 failed.
-   D2 Depth maximum-arrival-gap threshold: 0.35 seconds.
-   D3 RGB--Depth association: 821 accepted pairs, 15 unmatched RGB and
    44 unmatched Depth at 10 ms.
-   D3 later status: CSV-level replay, repeatability and fault-injection
    checks completed within documented scope.

------------------------------------------------------------------------

## 8. Known limitations and deferred validation

  -----------------------------------------------------------------------------
  ID                      Area                    Current limitation
  ----------------------- ----------------------- -----------------------------
  SM-D-L01                Fault event history     No persistent fault/recovery
                                                  event logger.

  SM-D-L02                Complete transition     No single continuous
                          evidence                machine-auditable record of
                                                  the complete interruption and
                                                  recovery sequence.

  SM-D-L03                IMU fault injection     Independent IMU interruption
                                                  and recovery were not
                                                  demonstrated.

  SM-D-L04                Estimator continuity    VIO/SLAM response to camera
                                                  interruption was not
                                                  validated.

  SM-D-L05                Downstream fallback     Estimator/flight-controller
                                                  fallback was not validated.

  SM-D-L06                Threshold qualification The 350 ms Depth monitor
                                                  threshold was not qualified
                                                  against downstream estimator
                                                  requirements.

  SM-D-L07                Long-duration           Long-duration statistical
                          reliability             qualification was not
                                                  performed.

  SM-D-L08                Flight-level fault      No flight-level
                          tolerance               fault-tolerance qualification
                                                  was performed.

  SM-D-L09                Payload replay          Original RGB/Depth payload
                                                  reconstruction was not part
                                                  of CSV-level D3 acceptance.

  SM-D-L10                ROS 2 replay            Full ROS 2 topic/rosbag
                                                  playback was not established
                                                  by D3.
  -----------------------------------------------------------------------------

These limitations must remain visible in integrated acceptance
documentation. They must not be silently converted into PASS results.

------------------------------------------------------------------------

## 9. Relationship to other Sensor Management workstreams

SM-D consumes acquisition interfaces established by SM-A. It does not
own acquisition itself.

  -----------------------------------------------------------------------
  Workstream              Responsibility          Relationship to SM-D
  ----------------------- ----------------------- -----------------------
  SM-A --- Acquisition &  Acquire RGB, Depth and  Supplies streams
  Interface               IMU data and expose ROS monitored by D1/D2
                          2 interfaces            

  SM-B --- Timing &       Assess timestamp        SM-D timestamp checks
  Synchronization         provenance and temporal do not replace SM-B
                          relationships           synchronization
                                                  acceptance

  SM-C --- Calibration &  Establish camera/IMU    SM-D health status does
  Coordinates             calibration and         not establish geometric
                          coordinate references   calibration

  SM-D --- Health & Data  Monitor operational     Owns D1, D2 and D3
  Integrity               stream health and       
                          validate recorded-data  
                          integrity               

  SM-E --- Integrated     Consolidate evidence    Uses SM-D results and
  Acceptance              and assess subsystem    limitations; does not
                          acceptance              reimplement SM-D
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 10. Final SM-D completion statement

SM-D completed the documented sensor-health monitoring, controlled
camera fault/recovery validation and CSV-level
data-integrity/offline-analysis work.

The existing health monitor was reused rather than duplicated. D1
demonstrated recorded health monitoring and JSON status reporting for
RGB, Depth and IMU. D2 demonstrated camera-stream stale detection, fault
isolation from the IMU stream, recovery classification after RealSense
restoration and a regression result of 23 passed, 1 skipped and 0
failed. D3 was accepted for CSV-level dataset integrity, offline
replay/analysis, repeatability and fault-injection checks using the
existing dataset.

**Final disposition:**

-   **D1:** Completed / demonstrated.
-   **D2:** Closed within original documented scope.
-   **D3:** Accepted within CSV-level scope.

SM-D completion does not establish physical sensor synchronization,
geometric calibration, VIO/SLAM continuity, estimator or
flight-controller fallback, full ROS 2 payload replay, long-duration
reliability or flight-level fault tolerance. These remain separate
engineering and acceptance concerns.

------------------------------------------------------------------------

## 11. Evidence and artifact index

  ----------------------------------------------------------------------------------------------------------------------
  Evidence item           Project reference / location                                           Purpose
  ----------------------- ---------------------------------------------------------------------- -----------------------
  Existing health-monitor `ros_WS/src/sensor_node/sensor_node/health/sensor_health_monitor.py`   D1 monitoring
  implementation                                                                                 implementation
                                                                                                 reviewed/reused

  Health-report topic     `/sensor_management/health`                                            JSON health-state
                                                                                                 interface

  D1 monitoring snapshot  SM-D runtime monitoring record                                         Per-stream rates, gaps,
                                                                                                 ages, counts and status

  D2 closure summary      SM-D2 work summary / closure record                                    Controlled
                                                                                                 interruption, recovery,
                                                                                                 threshold and
                                                                                                 regression results

  D2 regression result    23 passed, 1 skipped, 0 failed                                         Automated regression
                                                                                                 evidence

  D3 dataset              `data/concurrent_sensor_captures/20261026_212010/`                     Existing recorded
                                                                                                 sensor metadata

  D3 association outputs  `sm02b_association_10ms/`                                              Matched/unmatched
                                                                                                 RGB--Depth records and
                                                                                                 summary

  D3 detailed report      `reports/SM-D3_Dataset_Integrity_Offline_Replay_Report.md`             Detailed CSV-level
                                                                                                 integrity and offline
                                                                                                 replay evidence; verify
                                                                                                 file presence in
                                                                                                 repository
  ----------------------------------------------------------------------------------------------------------------------

### 11.1 Command transcript completion note

For strict reproducibility, the repository's original command history
and scripts should be linked or copied into this section when available:

-   Exact D1 launch command and runtime invocation.
-   Exact D2 pytest command and test target.
-   Exact controlled RealSense interruption/restoration procedure.
-   Exact D3 replay/validation script path and command-line arguments.

Until those records are attached, the diagnostic commands in Sections 3
and 6 remain inspection/reproduction examples, not historical execution
transcripts.

------------------------------------------------------------------------

**Document end --- SM-D Sensor Health & Data Integrity**