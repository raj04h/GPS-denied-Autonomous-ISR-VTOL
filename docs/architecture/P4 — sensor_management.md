# SENSOR MANAGEMENT (SM) LAYER

## Detailed Technical Documentation --- Autonomous AI Project

  -----------------------------------------------------------------------
  Document field                      Value
  ----------------------------------- -----------------------------------
  Document                            Sensor Management Layer ---
                                      Detailed Technical Documentation

  System                              Autonomous AI

  Subsystem                           Sensor Management (SM)

  Baseline compute                    NVIDIA Jetson Orin NX

  OS / middleware                     Ubuntu 22.04 / ROS 2 Humble

  Workspace                           `~/sensor_ws`

  ROS package                         `sensor_node` (`ament_python`)

  Camera                              Intel RealSense D455

  LiDAR                               SLAMTEC RPLIDAR C1

  IMU source                          ZeroDrag Strix R0.1 / ArduPilot
                                      through MAVLink--MAVROS

  Document status                     Detailed consolidated engineering
                                      baseline

  Acceptance note                     Software work is documented;
                                      physical calibration and
                                      synchronization limitations remain
                                      open
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 1. Introduction

## 1.1 What is the Sensor Management layer?

The Sensor Management (SM) layer is the sensor-side foundation of the
Autonomous AI system. It is responsible for making sensor measurements
available to the rest of the autonomy software in a traceable,
temporally understood, geometrically interpretable and operationally
monitored form.

The autonomous system uses multiple sensors. Each sensor produces data
with different characteristics:

-   The RGB camera produces image frames.
-   The depth camera produces per-pixel distance measurements.
-   The LiDAR produces angular range measurements.
-   The IMU produces inertial measurements such as angular velocity and
    linear acceleration.

These measurements are not automatically suitable for direct combination
merely because their ROS 2 topics are publishing. They must be
understood in terms of source, message format, timestamp semantics,
coordinate frame, calibration and data quality.

The Sensor Management layer organizes these responsibilities into five
workstreams:

  -----------------------------------------------------------------------
  Workstream              Name                    Core responsibility
  ----------------------- ----------------------- -----------------------
  SM-A                    Acquisition & Interface Establish how sensor
                                                  data enters ROS 2 and
                                                  document the
                                                  interfaces.

  SM-B                    Timing &                Establish timestamp
                          Synchronization         provenance and temporal
                                                  relationships between
                                                  streams.

  SM-C                    Calibration &           Establish sensor
                          Coordinates             calibration parameters
                                                  and coordinate-frame
                                                  relationships.

  SM-D                    Sensor Health & Data    Monitor operational
                          Integrity               health, faults,
                                                  recovery and
                                                  recorded-data
                                                  integrity.

  SM-E                    Integrated Sensor       Consolidate evidence
                          Management Acceptance   and decide the
                                                  acceptance status of
                                                  the combined subsystem.
  -----------------------------------------------------------------------

## 1.2 Why the autonomy system needs SM

Downstream autonomy components depend on reliable sensor inputs:

-   VIO uses camera observations and inertial measurements to estimate
    motion.
-   SLAM uses observations and motion estimates to construct and
    maintain a map.
-   State estimation combines measurements into a consistent estimate of
    vehicle state.
-   Perception extracts semantic or geometric information from sensor
    data.
-   Mapping and navigation consume spatially meaningful observations.

A problem in the sensor layer can propagate into these systems. Examples
include:

-   A camera topic stops publishing.
-   An IMU message arrives but carries an ambiguous or discontinuous
    timestamp.
-   A depth image is associated with the wrong RGB frame.
-   A transform exists in TF but does not represent the physical
    mounting arrangement.
-   A sensor continues publishing at an unexpectedly reduced rate.
-   A recording contains gaps or timestamp anomalies.

SM is intended to expose and document these conditions before downstream
consumers treat the measurements as valid inputs.

## 1.3 What SM does not do

SM is not the perception or navigation stack. It does not itself:

-   Detect or classify objects.
-   Track objects.
-   Estimate the vehicle trajectory.
-   Perform VIO or SLAM.
-   Generate a navigation map.
-   Plan paths or trajectories.
-   Generate guidance commands.
-   Control motors or the flight controller.

Those are downstream capabilities. SM provides their sensor-input
foundation and operational evidence.

A health monitor detecting a failed sensor does not prove that VIO, SLAM
or the flight controller can safely continue. Estimator fallback,
degraded navigation and vehicle safety responses require separate
system-level integration and acceptance testing.

------------------------------------------------------------------------

# 2. System configuration and interfaces

## 2.1 Hardware and software baseline

  Component                        Project baseline
  -------------------------------- ---------------------------------
  Onboard computer                 NVIDIA Jetson Orin NX
  Operating system                 Ubuntu 22.04
  Robotics middleware              ROS 2 Humble
  ROS 2 workspace                  `~/sensor_ws`
  Sensor package                   `sensor_node`
  Package build type               `ament_python`
  RGB-D camera                     Intel RealSense D455
  2D LiDAR                         SLAMTEC RPLIDAR C1
  Flight controller / IMU source   ZeroDrag Strix R0.1 / ArduPilot
  Camera ROS driver                `realsense2_camera`
  LiDAR ROS driver                 `sllidar_ros2`
  IMU ROS bridge                   MAVROS
  Visualization                    RViz2

The actual onboard compute baseline is Orin NX. Older records that
mention a different Jetson variant should not override the corrected
project baseline.

## 2.2 Sensor measurement characteristics

  ----------------------------------------------------------------------------------------
  Sensor            Measurement       ROS representation            Main downstream use
  ----------------- ----------------- ----------------------------- ----------------------
  D455 RGB          Image intensity / `sensor_msgs/msg/Image`       Visual feature
                    color                                           extraction, detection,
                                                                    tracking and mapping

  D455 Depth        Per-pixel depth   `sensor_msgs/msg/Image`       3D geometry, depth
                                                                    association and scene
                                                                    understanding

  RPLIDAR C1        Angular distance  `sensor_msgs/msg/LaserScan`   Planar range geometry
                    samples                                         and
                                                                    obstacle/environment
                                                                    representation

  Strix IMU         Angular velocity  `sensor_msgs/msg/Imu`         Inertial propagation
                    and linear                                      and motion estimation
                    acceleration                                    
  ----------------------------------------------------------------------------------------

The table describes the sensor roles. It does not assert that every
downstream consumer is already implemented or connected.

## 2.3 Conceptual architecture

``` text
                         PHYSICAL SENSORS
       ┌──────────────────┬──────────────────┬──────────────────┐
       │ Intel D455       │ RPLIDAR C1       │ Strix R0.1       │
       │ RGB + Depth      │ LaserScan        │ IMU / RAW_IMU    │
       └─────────┬────────┴─────────┬────────┴────────┬─────────┘
                 │                 │                 │
                 └─────────────────┴─────────────────┘
                                   │
                         ROS 2 DATA INTERFACES
                                   │
                      SM-A — ACQUISITION & INTERFACE
                                   │
          ┌────────────────────────┼────────────────────────┐
          │                        │                        │
 SM-B — TIMING &          SM-C — CALIBRATION &       SM-D — HEALTH &
 SYNCHRONIZATION          COORDINATES                DATA INTEGRITY
          │                        │                        │
          └────────────────────────┼────────────────────────┘
                                   │
                        SENSOR STATUS / METADATA /
                       TIMING AND CALIBRATION EVIDENCE
                                   │
                   SM-E — INTEGRATED ACCEPTANCE REVIEW
                                   │
                   SENSOR INPUTS AND BASELINE STATUS
                                   │
               VIO / SLAM / ESTIMATION / PERCEPTION /
                         MAPPING / NAVIGATION
```

This is a responsibility architecture. It does not imply that A--E are
five executable ROS 2 nodes. A--D may consist of drivers, bridges,
configuration, monitoring components and verification procedures. E is
primarily an evidence and acceptance activity.

## 2.4 Workstream ownership

The ownership rule is that each engineering capability has one primary
workstream owner:

  -----------------------------------------------------------------------
  Capability              Owner                   Other workstreams may
                                                  consume
  ----------------------- ----------------------- -----------------------
  Sensor acquisition and  SM-A                    SM-B, SM-C, SM-D
  interface definition                            

  Timestamp provenance    SM-B                    SM-D, downstream
  and temporal validity                           estimators

  Calibration and         SM-C                    VIO, SLAM, perception,
  coordinate validity                             mapping

  Operational health and  SM-D                    System supervisor,
  data integrity                                  dashboard, test reports

  Integrated acceptance   SM-E                    All evidence from A--D
  -----------------------------------------------------------------------

For example, SM-D consumes topics identified by SM-A. This does not make
health monitoring an SM-A responsibility.

------------------------------------------------------------------------

# 3. SM-A --- Acquisition & Interface

## 3.1 Purpose

SM-A establishes the acquisition boundary between physical sensors and
ROS 2. Its job is to answer:

1.  Which physical sensor is providing the measurement?
2.  Which driver, bridge or interface delivers it?
3.  Which ROS 2 topic carries the measurement?
4.  Which ROS message type is used?
5.  What is the reported frame ID?
6.  What timestamp field is available, and what is known about its
    source?
7.  What are the measurement units and message conventions?
8.  Which properties have been demonstrated, and which remain
    unverified?

The result is an authoritative and traceable sensor-interface inventory.

## 3.2 D455 camera acquisition

The Intel RealSense D455 supplies RGB and depth streams to ROS 2 through
`realsense2_camera`.

### Verified interfaces

  ----------------------------------------------------------------------------------------------------------
  Topic                                               ROS message type               Meaning
  --------------------------------------------------- ------------------------------ -----------------------
  `/camera/camera/color/image_raw`                    `sensor_msgs/msg/Image`        RGB image stream

  `/camera/camera/depth/image_rect_raw`               `sensor_msgs/msg/Image`        Rectified depth image
                                                                                     stream

  `/camera/camera/aligned_depth_to_color/image_raw`   `sensor_msgs/msg/Image`        Depth image aligned to
                                                                                     the color stream

  Camera `CameraInfo` topics                          `sensor_msgs/msg/CameraInfo`   Camera model and
                                                                                     calibration metadata
  ----------------------------------------------------------------------------------------------------------

### RGB image

The RGB stream represents the camera's color observations. It is
consumed by visual processing components such as feature extraction,
object detection, tracking and visual mapping.

The image message includes a header and image payload. The header
provides a timestamp and frame identifier, but the timestamp's exact
acquisition semantics must be assessed under SM-B. The frame identifier
must be interpreted using the camera frame definitions and SM-C
calibration records.

### Depth image

The depth stream represents range information associated with image
pixels. It can support geometric reasoning and 3D reconstruction.

Depth values must be interpreted using the correct encoding, scale and
camera calibration. The existence of a depth topic does not itself prove
metric accuracy. Depth scale and calibration consistency are SM-C
concerns.

### Aligned depth

The aligned-depth stream provides depth registered to the color image
geometry through the RealSense pipeline configuration. This is useful
when a downstream component needs to associate RGB pixels with depth
values.

Software alignment should not be confused with independent validation of
the camera's intrinsic and RGB--Depth extrinsic accuracy.

### CameraInfo

The CameraInfo interfaces expose camera-model parameters such as image
dimensions, intrinsic matrix, distortion model and coefficients, and
projection information. These parameters are inputs to geometric image
processing.

CameraInfo availability is an interface fact. Calibration correctness
and independent validation remain SM-C responsibilities.

## 3.3 RPLIDAR C1 acquisition

The SLAMTEC RPLIDAR C1 is integrated through the `sllidar_ros2` driver.

### Recorded configuration

  Property                   Recorded value
  -------------------------- -----------------------------
  Serial device used         `/dev/ttyUSB0`
  Baud rate                  `460800`
  ROS topic                  `/scan`
  Message type               `sensor_msgs/msg/LaserScan`
  Frame ID                   `laser`
  Observed scan frequency    Approximately 10 Hz
  Observed sample rate       5 kHz
  Configured maximum range   16 m

The `/scan` message represents angular range samples with scan metadata,
including angular limits/increment, timing fields, range limits and the
ranges array.

The scan's frame ID identifies the coordinate frame in which the range
measurements are expressed. The frame must be connected to the system
reference through a physically valid transform before the data is
interpreted in camera or vehicle coordinates.

The LiDAR driver publishing `/scan` verifies acquisition delivery. It
does not calibrate the LiDAR mounting transform or establish
camera--LiDAR geometric alignment.

## 3.4 Strix R0.1 IMU acquisition

The Strix flight controller exposes inertial measurements through the
MAVLink/MAVROS interface.

### Recorded ROS interfaces

  -----------------------------------------------------------------------------
  Topic                         Message type            Recorded evidence
  ----------------------------- ----------------------- -----------------------
  `/uas1/mavros/imu/data_raw`   `sensor_msgs/msg/Imu`   RAW_IMU delivery
                                                        demonstrated;
                                                        approximately 49.94--50
                                                        Hz observed in recorded
                                                        tests

  `/uas1/mavros/imu/data`       `sensor_msgs/msg/Imu`   Previously reported
                                                        silent; do not assume
                                                        active without new
                                                        evidence

  `/sensor/imu`                 Project-specific        Custom publisher
                                interface               delivery was not
                                                        established in the
                                                        cited acquisition
                                                        evidence

  `/sensor_management/health`   `std_msgs/msg/String`   Health JSON publication
                                                        observed; monitoring
                                                        capability is owned by
                                                        SM-D
  -----------------------------------------------------------------------------

### IMU measurement meaning

The `sensor_msgs/msg/Imu` message provides:

-   Orientation field.
-   Angular velocity.
-   Linear acceleration.
-   Covariance fields for the associated quantities.

The actual availability and validity of each field must be determined
from the source path and recorded messages. A message type having an
orientation field does not prove that a valid orientation estimate is
being supplied.

Units and coordinate conventions must be checked against the MAVLink
source, MAVROS plugin configuration and message evidence. The IMU frame
and physical orientation are SM-C concerns.

### IMU provenance caution

The project records include separate paths and experiments:

-   Direct MAVLink logging.
-   MAVROS RAW_IMU delivery.
-   A custom ROS IMU publisher path.

These are separate test paths. They must not be represented as one
end-to-end integrated data path unless the implementation and runtime
evidence demonstrate that relationship.

The authoritative ROS interface demonstrated in the recorded tests is
`/uas1/mavros/imu/data_raw`. The previously silent
`/uas1/mavros/imu/data` and unestablished `/sensor/imu` must not be
described as active interfaces without new evidence.

## 3.5 SM-A interface inventory

  -----------------------------------------------------------------------------------------------------------------------
  Sensor            ROS interface                                       Message type                   Current
                                                                                                       interpretation
  ----------------- --------------------------------------------------- ------------------------------ ------------------
  D455 RGB          `/camera/camera/color/image_raw`                    `sensor_msgs/msg/Image`        RGB acquisition
                                                                                                       verified

  D455 Depth        `/camera/camera/depth/image_rect_raw`               `sensor_msgs/msg/Image`        Depth acquisition
                                                                                                       verified

  D455 aligned      `/camera/camera/aligned_depth_to_color/image_raw`   `sensor_msgs/msg/Image`        Aligned-depth
  depth                                                                                                interface
                                                                                                       enabled/verified
                                                                                                       in V1 integration

  D455 calibration  CameraInfo topics                                   `sensor_msgs/msg/CameraInfo`   Calibration
                                                                                                       metadata interface

  RPLIDAR C1        `/scan`                                             `sensor_msgs/msg/LaserScan`    Acquisition
                                                                                                       verified in later
                                                                                                       V1 integration

  Strix IMU         `/uas1/mavros/imu/data_raw`                         `sensor_msgs/msg/Imu`          RAW_IMU delivery
                                                                                                       demonstrated in
                                                                                                       recorded tests

  Strix IMU         `/uas1/mavros/imu/data`                             `sensor_msgs/msg/Imu`          Previously
                                                                                                       reported silent

  Custom IMU path   `/sensor/imu`                                       Project-specific               Delivery not
                                                                                                       established in
                                                                                                       cited evidence

  Health monitor    `/sensor_management/health`                         `std_msgs/msg/String`          Health JSON
                                                                                                       publication
                                                                                                       observed
  -----------------------------------------------------------------------------------------------------------------------

## 3.6 What SM-A hands to the other workstreams

SM-A supplies the interface contract that the other workstreams consume:

-   SM-B uses the actual topic and timestamp fields to inspect temporal
    behaviour.
-   SM-C uses frame IDs, CameraInfo and sensor measurement conventions
    to establish geometric meaning.
-   SM-D subscribes to the selected interfaces to monitor availability,
    rate, age and integrity.
-   SM-E checks that all workstreams refer to the same sensor
    configuration and data path.

If the topic, message type or acquisition path changes, the interface
inventory must be updated before downstream evidence is treated as
belonging to the new configuration.

## 3.7 SM-A completion meaning and status

SM-A is complete for its declared scope when sensor identity and
configuration are documented, topic names and message types are
supported by evidence, the authoritative IMU source is identified,
independent test paths are distinguished, and timestamp/frame/unit
provenance limitations are recorded.

**Current status:** Completed for the declared acquisition/interface
scope. The later Camera + LiDAR integration verified D455 and C1
acquisition. The Strix RAW_IMU interface was demonstrated in recorded
tests. IMU path provenance distinctions remain explicit.

Completion does not imply timing synchronization, calibration or
physical sensor alignment.

------------------------------------------------------------------------

# 4. SM-B --- Timing & Synchronization

## 4.1 Purpose

SM-B establishes when measurements were taken and what temporal
relationship can be defended between sensor streams.

The camera and IMU do not necessarily measure the world at the same rate
or use the same clock. A camera produces image frames at a comparatively
low rate, while an IMU produces higher-rate inertial samples. A
downstream estimator must associate image observations with inertial
measurements that correspond to the correct time interval.

Incorrect temporal association can introduce motion-estimation errors
even when every topic is publishing.

## 4.2 Timestamp types and semantics

The project has to distinguish at least these timestamp concepts:

  -----------------------------------------------------------------------
  Timestamp concept                   Meaning
  ----------------------------------- -----------------------------------
  Sensor/device timestamp             Time reported by the sensor or its
                                      firmware

  Exposure/measurement timestamp      Time the physical observation or
                                      measurement was made

  ROS header timestamp                Timestamp carried in the ROS
                                      message header

  Host callback timestamp             Host time recorded when software
                                      receives or handles the message

  Host monotonic timestamp            Monotonic host clock used for
                                      interval/arrival analysis
  -----------------------------------------------------------------------

These timestamps may be related, but they are not automatically
equivalent.

For example, a host callback timestamp includes transport, buffering,
scheduling and callback latency. It cannot be substituted for exposure
time without a validated timing model.

## 4.3 B4.1 --- RealSense timestamp provenance

The project record documents:

-   Intel RealSense D455 identity.
-   Camera serial number `235422301824`.
-   Camera firmware `5.17.0.9`.
-   `realsense2_camera` version `4.58.4`.
-   `librealsense2` version `2.58.4`.
-   SDK timestamp-domain mechanisms reviewed: `HARDWARE_CLOCK`,
    `SYSTEM_TIME` and `GLOBAL_TIME`.
-   ROS camera header timestamps identified.
-   Host monotonic timestamps recorded at camera callback entry.
-   RGB--Depth timestamp association evidence reviewed.

The historical active timestamp domain and exact exposure-time semantics
were not established. The existence of a timestamp and its monotonicity
do not prove hardware synchronization.

## 4.4 B4.2 --- Strix RAW_IMU timestamp provenance

The project record documents:

-   MAVLink `RAW_IMU`.
-   `RAW_IMU.time_usec` as the source of the recorded sensor timestamp.
-   `host_receive_monotonic_ns` as the host receive-time measurement.
-   The difference between sensor timestamp and host receive timestamp.
-   Possible MAVLink timestamp interpretations, including UNIX epoch and
    time since boot.
-   ROS IMU publisher timestamp behaviour.

The exact Strix firmware timestamp semantics remain unconfirmed. The ROS
IMU publisher was documented as using ROS clock time rather than
directly using `RAW_IMU.time_usec`.

Therefore, the definitive Strix sensor clock origin, firmware timestamp
semantics, sensor-to-host offset and sensor clock drift relative to host
are not established.

## 4.5 B4.3 --- Clock-domain relationship

A clock-domain assessment asks whether two timestamps share a common
time base or whether a mapping between them can be established.

The project compared camera sensor timestamps with camera host callback
timestamps, and Strix sensor timestamps with host receive timestamps.
Timestamp interval distributions, monotonicity and discontinuities were
reviewed.

A numerical difference between timestamps from different clock domains
is not automatically a clock offset. Before estimating offset or drift,
the timestamp origins and semantics must be known and the clocks must be
related through a defensible model.

The available evidence does not establish:

-   A calibrated camera-to-host clock mapping.
-   A calibrated Strix-to-host clock mapping.
-   Relative camera-to-IMU clock offset.
-   Relative clock drift.

## 4.6 B4.4 --- Camera--IMU temporal relationship

The project compared camera callback arrival times with IMU host receive
times and reviewed whether the available data supports offline
camera--IMU temporal calibration.

Recorded host-arrival comparison:

  Comparison                        Median absolute arrival difference        P95
  ------------------------------- ------------------------------------ ----------
  RGB callback -- IMU receive                                 4.723 ms   9.572 ms
  Depth callback -- IMU receive                               5.062 ms   9.570 ms

These are software-observed arrival-time differences. They are not
physical measurement-time offsets.

The project established a preliminary host-arrival relationship and
documented why the available evidence is insufficient for reliable
offline camera--IMU temporal calibration.

Not established:

-   Physical camera--IMU measurement-time offset.
-   Camera--IMU temporal calibration.
-   Validated camera-to-IMU clock mapping.
-   Camera--IMU hardware synchronization.

## 4.7 Historical stream-rate and continuity observations

### D455 capture observations

  Capture               Requested rate   RGB observed rate   Depth observed rate
  ------------------- ---------------- ------------------- ---------------------
  `20261026_203917`              30 Hz            29.32 Hz             29.337 Hz
  `20261026_211906`              30 Hz           14.988 Hz             14.988 Hz

Monotonicity was reported for both camera streams and long intervals
were identified. A significant difference between capture sessions was
observed. The approximately 15 Hz result in capture `211906` remained
unexplained in the timing record.

### Strix IMU observations

  Capture               Samples   Median sensor interval   Maximum sensor interval
  ------------------- --------- ------------------------ -------------------------
  `20261026_203459`       3,107                20.002 ms          4,360,320.105 ms
  `20261026_211803`       3,109                19.997 ms          4,810,717.405 ms

Sensor timestamp monotonicity was reported. Very large positive
timestamp discontinuities were identified, while host arrival intervals
were substantially more regular. The cause of the discontinuities
remained unknown.

**Key engineering finding:** Monotonic timestamps do not necessarily
mean continuous or reliable sensor timing.

## 4.8 RGB--Depth association evidence

A historical cross-sensor report recorded:

-   821 paired frames.
-   10 unmatched RGB frames.
-   50 unmatched Depth frames.
-   16.667 ms pairing tolerance.
-   0.0659 ms median absolute timestamp difference.
-   0.0662 ms P95 absolute timestamp difference.

This establishes timestamp-pairing behaviour under the reported software
association method. It does not prove exposure-time synchronization or
physical synchronization between independent sensors.

## 4.9 Synchronization acceptance requirements

The project proposed the following acceptance categories:

  -----------------------------------------------------------------------
  Requirement                         Meaning
  ----------------------------------- -----------------------------------
  SYNC-01 --- Timestamp integrity     Timestamp fields are valid and
                                      their semantics are known
                                      sufficiently for the intended use.

  SYNC-02 --- Sampling consistency    Observed stream rates and intervals
                                      meet approved application
                                      requirements.

  SYNC-03 --- Data continuity         Gaps, discontinuities and missing
                                      measurements are characterized
                                      against approved limits.

  SYNC-04 --- Common-time comparison  Cross-stream comparisons use a
                                      defensible common time basis.

  SYNC-05 --- Physical                Physical acquisition-time
  synchronization                     relationship is demonstrated
                                      against approved tolerances.
  -----------------------------------------------------------------------

The project record states that application-specific maximum allowable
jitter, gaps, latency and synchronization error thresholds had not yet
been established. Nominal targets of 30 Hz RGB, 30 Hz Depth and 50 Hz
IMU were proposed for formal approval, not recorded as final approved
acceptance limits.

Proposed classifications are `PASS`, `CONDITIONAL` and
`NOT DEMONSTRATED`.

## 4.10 B4.5 remaining evidence

  -----------------------------------------------------------------------
  Activity                            Recorded status
  ----------------------------------- -----------------------------------
  Synchronization requirements and    In progress; nominal-rate decision
  acceptance criteria                 and formal approval pending

  Camera timestamp integrity          Started; dataset metadata and
                                      first-interval checks reviewed;
                                      full-stream assessment pending

  IMU timestamp integrity             Pending

  Cross-sensor synchronization        Pending
  evidence                            

  Final synchronization acceptance    Pending
  report                              
  -----------------------------------------------------------------------

## 4.11 SM-B status

**Software timing investigation and evidence characterization completed
within documented scope; final physical/temporal synchronization is not
demonstrated.**

The project has documented timestamp provenance, clock-domain
limitations, historical interval observations and preliminary
host-arrival relationships. It has not established calibrated
camera--IMU clock offset/drift or physical measurement-time
synchronization.

------------------------------------------------------------------------

# 5. SM-C --- Calibration & Coordinates

## 5.1 Purpose

SM-C establishes the geometric meaning of measurements and the
coordinate relationships between sensors.

A sensor measurement is expressed relative to a coordinate frame. To
combine measurements from different sensors, the system must know how
each sensor's coordinate frame relates to the common reference frame.

SM-C covers:

-   Camera intrinsics and distortion.
-   Depth scale and RGB--Depth calibration.
-   IMU axis conventions and characterization.
-   Sensor frame naming and coordinate conventions.
-   Physical sensor mounting transforms.
-   Camera--IMU and camera--LiDAR spatial extrinsics.
-   Calibration validation, uncertainty and acceptance.

## 5.2 Camera intrinsics

Camera intrinsics describe the projection relationship between 3D points
in the camera coordinate system and 2D image coordinates.

The D455 calibration inventory includes RGB and depth intrinsics,
distortion information, depth scale, RGB--Depth extrinsics and ROS
CameraInfo parameters.

The intrinsic matrix commonly contains focal lengths and principal-point
coordinates. Distortion parameters describe lens-related deviations from
the ideal pinhole projection.

The calibration inventory provides the parameters needed by downstream
geometric processing. The presence of factory calibration data does not
by itself prove independent calibration accuracy under every stream
profile and operating mode.

## 5.3 Camera calibration consistency

The project compared RealSense SDK calibration parameters with ROS
CameraInfo parameters.

A focal-length discrepancy of approximately 0.63 pixels was identified
in one RGB comparison. This discrepancy must be resolved against
matching stream profiles and independent validation. It must not be
silently treated as accepted calibration.

Camera calibration consistency and independent validation are distinct:

-   Consistency checks whether the SDK and ROS interfaces report
    compatible values for matching configurations.
-   Independent validation checks whether the parameters adequately
    describe the physical camera using suitable observations and
    residual analysis.

## 5.4 Depth scale and RGB--Depth geometry

Depth values require a correct scale to convert the stored
representation into metric distance. RGB--Depth extrinsics describe the
spatial relationship between the color and depth sensing coordinate
systems.

The D455 provides aligned depth to the color stream through the driver
pipeline. This makes pixel-level association more convenient for
downstream software.

However, aligned-depth publication does not independently establish the
accuracy of depth scale or RGB--Depth extrinsics. Those require
calibration evidence and validation.

## 5.5 IMU characterization

The project records include stationary IMU datasets, accelerometer and
gyroscope statistics, preliminary noise analysis and a physical
signed-axis mapping experiment.

IMU characterization is important because inertial measurements contain
sensor bias, noise and scale-factor errors. These parameters affect the
inertial propagation used by VIO and state estimation.

The calibration roadmap identifies the following analysis areas:

-   Gyroscope stationary bias and bias stability.
-   Accelerometer stationary bias.
-   Gyroscope noise and Allan deviation.
-   Angle Random Walk (ARW).
-   Bias instability.
-   Rate Random Walk where the dataset supports its estimation.
-   Accelerometer noise and measurement variance.
-   Scale-factor validation.
-   Physical axis signs and orientation.

The existing stationary dataset `strix_stationary_clean_120s` was
identified as a dataset to analyze before collecting another stationary
recording. The recommended approach is to extract the maximum
information from the existing dataset first.

The signed-axis mapping experiment was completed, but numerical
calibration coefficients were not independently validated and accepted
in the documented baseline. Temperature compensation was deferred to V2.

Stationary data alone cannot establish the complete physical axis
mapping; controlled rotations and physical board/sensor identification
are needed for that.

## 5.6 Coordinate frames

A coordinate frame defines an origin and axis directions. Every sensor
measurement and transform must be interpreted with respect to the
relevant frame convention.

The D455 driver publishes internal camera frame relationships,
including:

``` text
camera_link
├── camera_color_frame
│   └── camera_color_optical_frame
└── camera_depth_frame
    └── camera_depth_optical_frame
```

The optical frames use camera optical coordinate conventions. These
should not be casually treated as equivalent to a robotics body-frame
convention.

The project has also reviewed MAVROS/IMU frame structures. A message
frame ID or a connected TF edge is not proof that the physical sensor
axes have been measured and aligned to the vehicle.

## 5.7 Bench reference and current Camera + LiDAR TF tree

The later Camera + LiDAR V1 integration established a temporary common
reference frame named `bench_link`.

``` text
bench_link
├── camera_link
│   ├── camera_color_frame
│   │   └── camera_color_optical_frame
│   └── camera_depth_frame
│       └── camera_depth_optical_frame
└── laser
```

The external transforms currently configured are:

  Parent         Child           Translation   Rotation
  -------------- --------------- ------------- -------------
  `bench_link`   `camera_link`   0, 0, 0 m     0, 0, 0 rad
  `bench_link`   `laser`         0, 0, 0 m     0, 0, 0 rad

These identity transforms are temporary software placeholders. They tell
ROS that the child frame has the same origin and orientation as the
parent. They do not describe the actual physical mounting geometry
unless independent measurement confirms that geometry.

The current tree does not establish:

-   Strix IMU to `bench_link`.
-   Camera to IMU extrinsics.
-   LiDAR to IMU extrinsics.
-   Physical camera-to-LiDAR extrinsics.
-   UAV `base_link` integration.

## 5.8 Physical extrinsics and transform mathematics

A rigid transform describes the position and orientation of one
coordinate frame relative to another.

For the calibration plan, the physical references are:

  -----------------------------------------------------------------------
  Frame                               Intended physical reference
  ----------------------------------- -----------------------------------
  `bench_link`                        Geometric center of the D455
                                      housing, as defined in the
                                      calibration plan

  `camera_link`                       RealSense driver-defined camera
                                      reference

  `imu_link`                          Physical IMU sensing reference on
                                      Strix R0.1
  -----------------------------------------------------------------------

The plan is to establish:

\[ {}\^{bench}T\_{camera} \]

and

\[ {}\^{bench}T\_{imu} \]

Then derive:

\[ {}\^{camera}T\_{imu} = ({}^{bench}T\_{camera})^{-1}
{}\^{bench}T\_{imu} \]

The physical IMU location and orientation must be identified from the
actual IMU chip and PCB layout. The flight-controller board center must
not be assumed to be the IMU origin.

For Camera + LiDAR, the physical transforms from the common bench
reference to the camera and LiDAR must be measured using the same origin
and axis convention. Translation is expressed in metres and orientation
must use a documented rotation convention.

## 5.9 Intended vehicle-level frame architecture

The intended future vehicle architecture is:

``` text
base_link
├── camera_link
│   ├── camera_color_frame
│   │   └── camera_color_optical_frame
│   └── camera_depth_frame
│       └── camera_depth_optical_frame
├── laser
└── strix_imu_link
```

This is the target architecture, not the currently verified bench TF
tree. Physical transforms must be measured after the actual UAV mounting
arrangement is finalized.

A bench calibration can be completed as an intermediate engineering
step. Final UAV calibration must be repeated or revalidated after
sensors are installed on the actual airframe, because mounting geometry
may change.

## 5.10 Calibration validation

Once spatial and temporal calibration are available, integrated
validation should include:

-   Reprojection error checks.
-   Camera intrinsic consistency and independent validation.
-   RGB--Depth extrinsic validation.
-   Camera--IMU extrinsic validation.
-   TF connectivity and frame-convention checks.
-   Measurement uncertainty documentation.
-   Controlled visual-inertial dataset evaluation.
-   Estimator consistency and trajectory-stability analysis.

A connected TF tree is necessary for transform-based processing, but it
is not sufficient for calibration acceptance.

## 5.11 SM-C status

**Software and documented calibration work completed within defined
scope; final physical coordinate and extrinsic validation remains
open.**

Completed/documented work includes camera calibration inventory,
SDK-to-ROS comparison, stationary IMU analysis, signed-axis mapping
experiment and coordinate-frame review.

Outstanding acceptance items include independent calibration validation
where identified, numerical IMU coefficient validation, physical
sensor-to-body transforms, camera--IMU spatial extrinsics and physical
camera--LiDAR mounting calibration. V1 physical sensor calibration was
deferred to V2.

------------------------------------------------------------------------

# 6. SM-D --- Sensor Health & Data Integrity

## 6.1 Purpose

SM-D determines whether sensor streams remain operational and whether
their incoming or recorded data satisfies defined health and integrity
checks.

SM-D is a runtime monitoring capability. It consumes the sensor
interfaces established by SM-A and evaluates their behaviour over time.

The three established activities are:

-   D1 --- Sensor Health Monitoring.
-   D2 --- Fault Detection and Recovery.
-   D3 --- Data Integrity and Offline Replay.

## 6.2 D1 --- Sensor Health Monitoring

The monitor evaluates whether expected sensor data is arriving and
whether its observed behaviour remains within configured monitoring
conditions.

The documented monitoring capabilities include:

  -----------------------------------------------------------------------
  Monitoring item                     Engineering meaning
  ----------------------------------- -----------------------------------
  Availability                        Whether messages are being received
                                      from the expected interface

  Observed rate                       How frequently messages arrive over
                                      the monitoring window

  Last-message age                    How long it has been since the most
                                      recent message

  Arrival gap                         Time interval between consecutive
                                      received messages

  Estimated missing messages          Approximation of expected messages
                                      not observed, based on
                                      configured/estimated rate

  Timestamp validity                  Whether timestamp values can be
                                      parsed and assessed

  Timestamp regression                Whether timestamps move backwards
                                      or exhibit invalid ordering

  Per-sensor health                   State assigned to each monitored
                                      stream

  Aggregate health                    Combined summary of monitored
                                      sensor conditions
  -----------------------------------------------------------------------

The existing `sensor_health_monitor.py` implementation was reviewed and
reused. The project records describe JSON health publication through
`/sensor_management/health` using `std_msgs/msg/String`.

### Interpreting monitoring values

-   A topic can exist while no messages are arriving.
-   A topic can publish while operating at a lower rate than expected.
-   A recent message does not prove the stream has been continuous.
-   A high observed rate does not prove timestamp integrity.
-   A stream can become stale while other sensor streams remain healthy.

Health states such as `HEALTHY` and `STALE` should be interpreted
according to the implementation's configured rules. Historical
observations are not universal thresholds.

## 6.3 Recorded health snapshot

One recorded session reported:

  Stream     Observed rate   Maximum gap   Message age Reported state
  -------- --------------- ------------- ------------- ----------------
  RGB             14.78 Hz      133.7 ms         57 ms HEALTHY
  Depth           13.16 Hz      200.3 ms         54 ms HEALTHY
  IMU             49.92 Hz       32.7 ms          1 ms HEALTHY

These figures are historical observations from a specific session. They
are not live readings and must not be interpreted as approved
system-wide acceptance thresholds.

## 6.4 D2 --- Fault Detection and Recovery

D2 verifies that a sensor interruption can be detected and that recovery
can be observed after the stream returns.

The documented controlled camera interruption test demonstrated:

1.  RGB and Depth streams were interrupted.
2.  The health monitor detected the loss of expected camera messages.
3.  RGB and Depth transitioned to `STALE`.
4.  The IMU remained `HEALTHY`.
5.  After camera restoration, RGB and Depth returned to `HEALTHY`.

This demonstrates fault-state detection and recovery-state reporting
within the tested health-monitor scope.

It does not prove that downstream consumers automatically switch to
another sensor, that VIO/SLAM remains continuous, or that the aircraft
can safely continue a mission. Those behaviours require separate
system-level integration tests.

## 6.5 D3 --- Data Integrity and Offline Replay

D3 evaluates the integrity and repeatability of recorded sensor data and
the analysis/replay workflow.

The documented project scope includes:

-   CSV-level data integrity checks.
-   Offline analysis and replay.
-   Repeatability checks.
-   Fault-injection checks.

The purpose is to identify whether recorded data can be inspected and
replayed consistently and whether injected data faults are detected by
the test process.

Offline replay is a verification method. It is not equivalent to
real-time hardware operation, and a successful replay does not prove
physical sensor synchronization or estimator flight performance.

## 6.6 Regression evidence

The project records report:

  Test result     Count
  ------------- -------
  Passed             23
  Skipped             1
  Failed              0

This is the recorded regression result for the documented test run. It
should not be generalized to tests or code revisions that were not part
of that run.

## 6.7 SM-D status

**Completed within the documented test scope.**

Health monitoring, controlled camera interruption/recovery, regression
testing and data integrity/offline replay work were completed as
recorded.

The accepted scope does not include proof of downstream VIO/SLAM
continuity, estimator fallback, flight-controller recovery or safe
flight behaviour following sensor failure.

------------------------------------------------------------------------

# 7. SM-E --- Integrated Sensor Management Acceptance

## 7.1 Purpose

SM-E determines whether the complete Sensor Management subsystem
satisfies its requirements when SM-A, SM-B, SM-C and SM-D are considered
together.

Passing each workstream independently is not sufficient. The interfaces,
timestamps, frames, calibration records and health evidence must be
mutually consistent.

SM-E is an evidence consolidation and acceptance activity. It is not
another runtime sensor-processing node.

## 7.2 E1 --- Cross-workstream consistency review

E1 consolidates the latest evidence and checks for contradictions or
outdated findings.

The corrected project baseline records:

  -----------------------------------------------------------------------
  Area                                Corrected status
  ----------------------------------- -----------------------------------
  SM-A --- Acquisition & Interface    Completed; actual compute platform
                                      is NVIDIA Jetson Orin NX

  SM-B --- Timing & Synchronization   Software work completed; final
                                      physical/temporal synchronization
                                      outstanding

  SM-C --- Calibration & Coordinates  Software/documented calibration
                                      work completed; final
                                      coordinate-frame and physical
                                      extrinsic calibration outstanding

  SM-D1 --- Health Monitoring         Completed

  SM-D2 --- Fault & Recovery          Completed within documented test
                                      scope

  SM-D3 --- Data Integrity & Offline  Completed, including CSV-level
  Replay                              replay, repeatability and
                                      fault-injection checks
  -----------------------------------------------------------------------

E1 also corrected previous findings:

  -----------------------------------------------------------------------
  Finding                             Corrected disposition
  ----------------------------------- -----------------------------------
  Orin NX vs another Jetson variant   Resolved; use Orin NX

  Integrated acquisition delivery     Do not retain as open solely
                                      because of an older review;
                                      software acquisition work is
                                      completed

  Camera--IMU timing                  Retain final synchronization as
                                      outstanding

  Camera calibration                  Retain only final validation still
                                      outstanding; do not incorrectly
                                      mark completed software work
                                      incomplete

  Physical coordinate transforms      Retain final physical
                                      coordinate/extrinsic calibration as
                                      outstanding

  D2 recovery                         Completed within documented
                                      verification scope

  D3 replay                           Completed within documented
                                      CSV-level scope

  Health interface consistency        Consistent

  RGB--Depth association vs physical  Preserve distinction; software
  synchronization                     association is not physical
                                      synchronization
  -----------------------------------------------------------------------

The rule is to reuse completed evidence and avoid repeating
implementation or tests without a specific engineering reason.

## 7.3 E2 --- Requirement assessment

E2 assesses each requirement using its available evidence and assigns a
defensible status.

The project uses requirement-level classifications such as:

-   `PASS`: evidence satisfies the defined requirement.
-   `PARTIAL`: some evidence exists, but a material acceptance element
    remains unresolved.
-   `FAIL`: evidence demonstrates that the requirement is not met.
-   `NOT TESTED`: no sufficient test evidence is available.

For timing-specific criteria, the SM-B record also proposed
`CONDITIONAL` and `NOT DEMONSTRATED`. The exact vocabulary should remain
tied to the relevant acceptance register rather than silently mixing
classifications.

The assessment must identify: - Requirement identifier. - Requirement
statement. - Evidence artifact or dataset. - Test/configuration
revision. - Result and rationale. - Limitations and dependencies. -
Responsible workstream.

## 7.4 E3 --- Final baseline and acceptance

The final acceptance record should state:

-   The hardware and software configuration covered.
-   Which sensor interfaces are included.
-   Which workstream evidence is accepted.
-   Which requirements are partial or not demonstrated.
-   Known calibration and timing limitations.
-   Any excluded hardware or later integration work.
-   The overall subsystem disposition.

## 7.5 Earlier integrated acceptance result

The earlier SM-E assessment recorded 24 requirements:

  Disposition      Count
  ------------- --------
  PASS                20
  PARTIAL              4
  FAIL                 0
  NOT TESTED           0
  **Total**       **24**

Overall disposition: **CONDITIONAL acceptance**.

The four partial areas were:

1.  Camera--IMU clock relationship.
2.  Physical camera--IMU synchronization.
3.  Physical sensor-to-body coordinate calibration.
4.  Camera--IMU spatial extrinsics.

This acceptance result belongs to the earlier documented
sensor-management scope. It predates the later Camera + LiDAR V1
integration.

## 7.6 New Camera + LiDAR scope boundary

The later V1 integration added RPLIDAR C1 acquisition and a bench TF
configuration. It established driver operation, `/scan` acquisition,
RViz visualization, persistent TF launch and software TF connectivity.

The earlier 20 PASS / 4 PARTIAL count must not be represented as
acceptance of the expanded Camera + LiDAR configuration. The revised
SM-A interface baseline and SM-E assessment must include the new LiDAR
evidence and explicitly retain physical camera--LiDAR calibration as
open.

## 7.7 SM-E status

**Earlier Camera + IMU baseline: conditionally accepted. Expanded
Camera + LiDAR baseline: requires updated integrated acceptance
evidence.**

SM-E must not be declared fully accepted until the acceptance scope is
updated and the outstanding physical timing and coordinate requirements
are resolved or formally dispositioned.

------------------------------------------------------------------------

# 8. Runtime operation: what happens when the sensor system starts?

## 8.1 Startup sequence

At startup, the Jetson boots and the ROS 2 environment is initialized.
Sensor drivers and interfaces are launched. The camera, LiDAR and IMU
data paths then begin publishing their respective messages.

Conceptually:

1.  Sensor drivers and bridges establish hardware communication.
2.  SM-A interfaces expose the measurements as ROS 2 topics.
3.  SM-B examines timestamps and temporal behaviour as messages arrive
    or as datasets are analyzed.
4.  SM-C supplies calibration metadata and coordinate transforms
    required by consumers.
5.  SM-D monitors message availability, rates, ages, gaps and integrity.
6.  SM-E uses recorded evidence and test results for engineering
    acceptance; it is not normally a per-message runtime stage.

## 8.2 Runtime role versus engineering workstream

  -----------------------------------------------------------------------
  Workstream                          Runtime/engineering nature
  ----------------------------------- -----------------------------------
  SM-A                                Runtime acquisition through sensor
                                      drivers and bridges

  SM-B                                Timing assessment and, where
                                      implemented, timestamp
                                      association/monitoring

  SM-C                                Configuration and transform
                                      availability; calibration
                                      validation is an engineering
                                      activity

  SM-D                                Runtime health monitoring plus
                                      fault/replay verification

  SM-E                                Engineering evidence review and
                                      acceptance decision
  -----------------------------------------------------------------------

Not every workstream must be a separate ROS 2 node. Exact publishers,
subscribers, callback behaviour, timers and launch relationships must be
determined from the actual source code and launch files.

## 8.3 Example: camera interruption

If the camera stops publishing while the IMU continues:

-   SM-A's camera topics stop receiving new messages.
-   SM-D detects stale RGB/Depth streams while the IMU may remain
    healthy.
-   SM-B cannot establish new camera-to-IMU associations during the
    camera interruption.
-   SM-C calibration data may remain available, but it cannot replace
    missing measurements.
-   SM-E records the observed fault behaviour against the relevant
    acceptance requirements.

This example does not imply that the estimator has a safe fallback. That
is a separate downstream behaviour to test.

------------------------------------------------------------------------

# 9. Camera + LiDAR V1 integration record

## 9.1 Integration objective

The V1 integration brings the D455 and RPLIDAR C1 into the same ROS 2
bench environment and provides a persistent software TF structure for
visualization and later calibration.

## 9.2 Recorded integration status

  Engineering activity                   Recorded status
  -------------------------------------- -----------------
  D455 driver installation               Complete
  RGB acquisition                        Verified
  Depth acquisition                      Verified
  RGB-aligned Depth                      Enabled
  D455 internal TF                       Verified
  RPLIDAR SDK and ROS driver             Built
  LiDAR `/scan` acquisition              Verified
  RViz2 visualization                    Demonstrated
  Common `bench_link`                    Established
  Persistent TF launch                   Implemented
  TF tree verification                   Passed
  Physical sensor mounting measurement   Pending
  Camera--LiDAR extrinsic calibration    Pending
  UAV `base_link` integration            Pending

## 9.3 Persistent configuration files

The integration uses:

``` text
~/sensor_ws/src/sensor_node/config/sensor_frames.yaml
~/sensor_ws/src/sensor_node/launch/sensor_tf.launch.py
```

The YAML defines the parent frame and the camera/LiDAR mounting
transforms. The launch file loads the YAML and starts two static
transform publishers.

The current YAML is a temporary bench configuration:

``` yaml
# TEMPORARY BENCH CONFIGURATION
# Identity transforms are placeholders, NOT calibrated extrinsics.

sensor_frames:
  parent_frame: bench_link

  camera:
    child_frame: camera_link
    translation: {x: 0.0, y: 0.0, z: 0.0}
    rotation: {roll: 0.0, pitch: 0.0, yaw: 0.0}

  lidar:
    child_frame: laser
    translation: {x: 0.0, y: 0.0, z: 0.0}
    rotation: {roll: 0.0, pitch: 0.0, yaw: 0.0}
```

The launch file creates:

``` text
camera_bench_tf
    bench_link → camera_link

lidar_bench_tf
    bench_link → laser
```

The package installation configuration includes the launch and YAML
files. Runtime dependencies recorded for the package include `launch`,
`launch_ros`, `tf2_ros`, `ament_index_python` and `python3-yaml`.

## 9.4 Reproduction procedure

These commands reproduce the documented bench setup. They are not a
flight-readiness procedure.

### Terminal 1 --- RealSense D455

**Environment: Jetson SSH terminal**

``` bash
source /opt/ros/humble/setup.bash

ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true \
  enable_depth:=true \
  align_depth.enable:=true
```

### Terminal 2 --- RPLIDAR C1

**Environment: Jetson SSH terminal**

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash

ros2 launch sllidar_ros2 sllidar_c1_launch.py \
  serial_port:=/dev/ttyUSB0 \
  serial_baudrate:=460800 \
  frame_id:=laser
```

### Terminal 3 --- Persistent TF

**Environment: Jetson SSH terminal**

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash

ros2 launch sensor_node sensor_tf.launch.py
```

Do not start additional manual static publishers for the same two
transforms while this launch is active.

### Terminal 4 --- RViz2

**Environment: Jetson desktop terminal inside Remmina**

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash

rviz2
```

Set the RViz fixed frame to:

``` text
bench_link
```

Displays can include:

  Display       Topic / source
  ------------- ---------------------------------------------------
  LaserScan     `/scan`
  RGB Image     `/camera/camera/color/image_raw`
  Depth Image   `/camera/camera/aligned_depth_to_color/image_raw`
  TF            TF

Visualization confirms that the streams can be displayed in the same
RViz session. It does not prove calibrated geometric fusion.

## 9.5 Verification commands

**Check available topics --- Jetson SSH terminal**

``` bash
source /opt/ros/humble/setup.bash
ros2 topic list
```

**Check camera frequency --- Jetson SSH terminal**

``` bash
ros2 topic hz /camera/camera/color/image_raw
```

**Check LiDAR frequency --- Jetson SSH terminal**

``` bash
ros2 topic hz /scan
```

**Inspect one LiDAR message --- Jetson SSH terminal**

``` bash
ros2 topic echo /scan --once
```

Check that the header reports:

``` yaml
header:
  frame_id: laser
```

**Check camera transform --- Jetson SSH terminal**

``` bash
ros2 run tf2_ros tf2_echo bench_link camera_link
```

**Check LiDAR transform --- another Jetson SSH terminal**

``` bash
ros2 run tf2_ros tf2_echo bench_link laser
```

**Generate the TF graph --- Jetson SSH terminal**

``` bash
ros2 run tf2_tools view_frames
```

The documented run generated `frames.pdf` and the expected camera/LiDAR
frame relationships were confirmed in the resulting graph.

These checks verify topic activity and the currently published software
transforms. They do not establish physical transform accuracy.

------------------------------------------------------------------------

# 10. Cross-workstream dependencies

The workstreams are separated by ownership but connected by
dependencies.

  -----------------------------------------------------------------------
  Dependency                          Why it matters
  ----------------------------------- -----------------------------------
  SM-A → SM-B                         Timing analysis needs known topics,
                                      message fields and timestamp
                                      provenance.

  SM-A → SM-C                         Calibration needs known sensor
                                      frames, message conventions and
                                      CameraInfo interfaces.

  SM-A → SM-D                         Health monitoring must subscribe to
                                      the correct interfaces and
                                      understand expected message types.

  SM-B → SM-C / VIO                   Temporal association is required to
                                      combine camera observations with
                                      the correct inertial measurements.

  SM-C → VIO / SLAM                   Geometric calibration and
                                      extrinsics are required to
                                      interpret measurements in a common
                                      frame.

  SM-D → system supervisor            Health status can inform
                                      higher-level monitoring, but safe
                                      fallback must be separately
                                      implemented and tested.

  SM-A--D → SM-E                      Integrated acceptance requires
                                      traceable evidence from every
                                      workstream.
  -----------------------------------------------------------------------

A downstream estimator should not consume an input as fully calibrated
or synchronized merely because the ROS topic is available.

------------------------------------------------------------------------

# 11. Engineering rules and interpretation constraints

These rules must be preserved in future design reviews and
documentation.

## 11.1 Acquisition is not synchronization

A message arriving on a ROS topic proves that a software interface
delivered a message. It does not prove that two sensors captured their
measurements at the same physical time.

## 11.2 Timestamp pairing is not physical synchronization

An approximate timestamp match or low RGB--Depth pairing error is
evidence about the software association method and timestamp values. It
is not proof of exposure-time synchronization.

## 11.3 Host arrival time is not sensor measurement time

Host callback and receive timestamps include transport and software
scheduling effects. They cannot be treated as physical measurement
timestamps without a validated model.

## 11.4 TF connectivity is not physical calibration

A connected TF tree proves that transforms are available to ROS.
Identity placeholders do not prove the physical mounting positions or
orientations.

## 11.5 Calibration inventory is not calibration acceptance

Factory calibration values, CameraInfo publication and SDK/ROS
consistency checks do not replace independent validation and uncertainty
analysis.

## 11.6 Sensor health is not estimator health

A health monitor can identify stale sensor data. It does not prove that
VIO/SLAM continues accurately, that fallback estimation works, or that
flight control remains safe.

## 11.7 Component testing is not integrated acceptance

Individual driver, timing, calibration and monitoring tests must be
assessed together. SM-E is the gate that checks the combined evidence
and configuration.

## 11.8 New hardware requires an updated acceptance scope

The earlier SM-E 20 PASS / 4 PARTIAL result predates the later LiDAR
integration. It cannot be reused as acceptance of the expanded Camera +
LiDAR subsystem without updating the scope and evidence.

------------------------------------------------------------------------

# 12. Consolidated current status

  --------------------------------------------------------------------------------------
  Workstream        Current status        What is established      What remains open
  ----------------- --------------------- ------------------------ ---------------------
  SM-A ---          Completed for         Camera and LiDAR ROS     Consolidate LiDAR
  Acquisition &     declared scope; later acquisition; recorded    into the
  Interface         D455 + C1 acquisition Strix RAW_IMU delivery   authoritative SM-A
                    verified                                       baseline and preserve
                                                                   IMU provenance
                                                                   distinctions

  SM-B --- Timing & Software timing       Timestamp provenance     Clock mapping,
  Synchronization   investigation         investigation,           offset/drift and
                    completed within      historical timing        physical camera--IMU
                    documented scope      behaviour and            synchronization
                                          host-arrival comparison  

  SM-C ---          Software/documented   Calibration inventory,   Physical mounting
  Calibration &     calibration work      SDK/ROS comparison, IMU  transforms, numerical
  Coordinates       completed within      characterization work    calibration
                    scope                 and frame review         acceptance and
                                                                   spatial extrinsics

  SM-D --- Sensor   Completed within      Health monitoring,       Downstream estimator
  Health & Data     documented test scope camera                   continuity and safe
  Integrity                               interruption/recovery,   vehicle response are
                                          regression tests, CSV    outside the
                                          replay and fault         demonstrated scope
                                          injection                

  SM-E ---          Earlier baseline      Earlier 24-requirement   Updated acceptance
  Integrated        conditionally         assessment: 20 PASS, 4   for Camera + LiDAR
  Acceptance        accepted              PARTIAL                  integration and
                                                                   closure/disposition
                                                                   of physical timing
                                                                   and geometry
  --------------------------------------------------------------------------------------

------------------------------------------------------------------------

# 13. Remaining engineering closure

The following items define the remaining sensor-subsystem engineering
scope. They are not claims of completed work.

## 13.1 Timing closure

-   Confirm camera timestamp domain and exposure timestamp semantics for
    the actual operating configuration.
-   Confirm Strix firmware timestamp semantics.
-   Establish defensible camera-to-host and Strix-to-host clock
    relationships.
-   Estimate and validate relative offset and drift using
    measurement-time evidence.
-   Approve application-specific limits for jitter, gaps, latency and
    synchronization error.
-   Demonstrate physical camera--IMU synchronization against those
    limits.
-   Update the synchronization acceptance report.

## 13.2 Calibration and coordinate closure

-   Resolve the identified RGB focal-length discrepancy against matching
    stream profiles.
-   Independently validate camera calibration and relevant depth
    geometry.
-   Complete IMU bias, noise, scale-factor and physical-axis
    characterization.
-   Identify the actual Strix IMU sensing element and its physical
    PCB-relative orientation.
-   Measure D455 and IMU reference transforms from a common bench
    reference.
-   Calculate and validate camera--IMU spatial extrinsics.
-   Measure physical D455 and RPLIDAR C1 mounting geometry.
-   Replace identity placeholders with measured camera/LiDAR transforms.
-   Validate camera--LiDAR extrinsics using suitable calibration
    observations and residual analysis.
-   Define the final UAV `base_link` and sensor-to-body transforms after
    physical installation.
-   Document uncertainty and calibration acceptance.

## 13.3 Integrated acceptance closure

-   Update the SM-A interface inventory to include RPLIDAR C1 and the
    later V1 launch/configuration.
-   Update SM-C records to distinguish camera internal TF, temporary
    bench transforms and physical extrinsics.
-   Update SM-E acceptance scope to include the expanded Camera + LiDAR
    configuration.
-   Retain the previous 20 PASS / 4 PARTIAL result only as the earlier
    baseline assessment.
-   Assess new requirements using explicit evidence and acceptance
    criteria.
-   Separately test downstream estimator behaviour and system-level
    response to sensor faults.

------------------------------------------------------------------------

# 14. Final engineering conclusion

The Sensor Management layer provides the acquisition, timing,
geometric-reference, health-monitoring and integrated acceptance
foundation for the Autonomous AI sensor subsystem.

The project has established ROS 2 acquisition for the RealSense D455 and
RPLIDAR C1, documented the Strix RAW_IMU interface evidence,
investigated timestamp provenance and timing behaviour, completed
substantial camera/IMU calibration documentation, implemented and tested
sensor health monitoring, and performed data-integrity and
offline-replay checks within the recorded scope.

The current V1 software integration is meaningful progress, but it must
not be confused with complete physical sensor validation. Physical
camera--IMU synchronization, final sensor-to-body coordinate
calibration, camera--IMU spatial extrinsics and camera--LiDAR extrinsics
remain unaccepted. The earlier SM-E conditional acceptance record
predates the LiDAR integration and must be revised before it can
represent the expanded subsystem.

**Current disposition:** Software acquisition, monitoring and documented
verification capabilities are established within the stated V1 scope.
Full physical calibration/synchronization acceptance and expanded
Camera + LiDAR integrated acceptance remain open.

------------------------------------------------------------------------

# 15. Document maintenance and revision control

Update this document whenever any of the following changes:

-   Sensor model, hardware revision, serial connection or firmware.
-   Jetson hardware or operating-system baseline.
-   ROS 2 distribution, driver or package version.
-   Topic names, message types, frame IDs, units or timestamp
    provenance.
-   Acquisition path or launch configuration.
-   Calibration parameters or physical mounting arrangement.
-   Health-monitor implementation or thresholds.
-   Fault/recovery, regression or replay evidence.
-   SM-E acceptance scope or disposition.

Every status change should cite the specific evidence artifact, dataset,
test run or software revision supporting it.

Use status language precisely:

-   **Implemented:** software/configuration exists.
-   **Observed:** behaviour was seen in a particular run.
-   **Verified:** a defined check passed against its stated expectation.
-   **Calibrated:** calibration parameters were estimated using a
    defined method.
-   **Validated:** independent or otherwise suitable evidence supports
    the result.
-   **Accepted:** formal criteria were met and the acceptance record was
    updated.
-   **Flight-proven:** behaviour was demonstrated in the relevant flight
    environment and operating envelope.

Do not promote a status from observed to verified, calibrated, accepted
or flight-proven without the corresponding evidence.