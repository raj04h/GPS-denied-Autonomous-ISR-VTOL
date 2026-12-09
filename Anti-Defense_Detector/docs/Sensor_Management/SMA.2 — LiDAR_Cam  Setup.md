# SMA.2 — Camera + LiDAR Integration

## 1. Purpose and scope

This document records the current Camera + LiDAR integration baseline:
sensor drivers, ROS topics, TF architecture, persistent transform
configuration, build/startup procedure, verification commands, and
remaining physical calibration work.

> **Important:** The external transforms from `bench_link` to
> `camera_link` and `laser` are identity transforms (zero translation
> and rotation). They establish software TF connectivity only. They are
> not measured mounting transforms or calibrated camera--LiDAR
> extrinsics.

This report does not claim validated camera--LiDAR geometric fusion,
VIO/SLAM, vehicle navigation, or autonomous flight.

## 2. System baseline

  Item                  Configuration
  --------------------- --------------------------------------------
  Onboard computer      NVIDIA Jetson Orin NX
  OS                    Ubuntu 22.04
  Middleware            ROS 2 Humble
  Camera / driver       Intel RealSense D455 / `realsense2_camera`
  LiDAR / driver        SLAMTEC RPLIDAR C1 / `sllidar_ros2`
  Workspace             `~/sensor_ws`
  Integration package   `sensor_node` (`ament_python`)
  Visualization         RViz2

## 3. Intel RealSense D455

### 3.1 Launch command

Run in a Jetson SSH terminal:

``` bash
source /opt/ros/humble/setup.bash
ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true \
  enable_depth:=true \
  align_depth.enable:=true
```

### 3.2 Verified topics

  ----------------------------------------------------------------------------------------------------------
  Topic                                               Message type                   Purpose
  --------------------------------------------------- ------------------------------ -----------------------
  `/camera/camera/color/image_raw`                    `sensor_msgs/msg/Image`        RGB image

  `/camera/camera/depth/image_rect_raw`               `sensor_msgs/msg/Image`        Native depth image

  `/camera/camera/aligned_depth_to_color/image_raw`   `sensor_msgs/msg/Image`        Depth registered to
                                                                                     color

  Camera `CameraInfo` topics                          `sensor_msgs/msg/CameraInfo`   Intrinsics and stream
                                                                                     metadata
  ----------------------------------------------------------------------------------------------------------

### 3.3 Internal camera TF

``` text
camera_link
├── camera_color_frame
│   └── camera_color_optical_frame
└── camera_depth_frame
    └── camera_depth_optical_frame
```

The RealSense driver publishes these internal relationships. The
external mounting transform is attached to `camera_link`, not directly
to an optical frame.

**Validation boundary:** RGB/depth acquisition and aligned-depth topic
availability were verified. Independent intrinsic accuracy, depth
metrology, and RGB--depth extrinsic validation remain outstanding.

## 4. SLAMTEC RPLIDAR C1

### 4.1 Serial interface

Active device:

``` text
/dev/ttyUSB0
```

Recorded persistent device path:

``` text
/dev/serial/by-id/usb-Silicon_Labs_CP2102N_USB_to_UART_Bridge_Controller_f609da89cd73ef11b2a1d18c8fcc3fa0-if00-port0
```

The CP210x USB-to-UART bridge was detected.

### 4.2 Launch command

Run in a separate Jetson SSH terminal:

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash
ros2 launch sllidar_ros2 sllidar_c1_launch.py \
  serial_port:=/dev/ttyUSB0 \
  serial_baudrate:=460800 \
  frame_id:=laser
```

### 4.3 Observed operating parameters

  Parameter                       Observed value
  ---------------- -----------------------------
  Scan mode                             Standard
  Sample rate                              5 kHz
  Maximum range                             16 m
  Scan frequency             Approximately 10 Hz
  ROS topic                              `/scan`
  Message type       `sensor_msgs/msg/LaserScan`
  Frame ID                               `laser`

The driver publishes scan data but does not define the external mounting
transform to the camera, bench, or vehicle frame.

## 5. TF architecture and current state

The RealSense driver published its internal camera tree. The LiDAR
published `/scan` with `header.frame_id: laser`, but its frame was
initially disconnected from the camera tree. A temporary common
reference frame, `bench_link`, was introduced.

### 5.1 Current verified hierarchy

``` text
bench_link
├── camera_link
│   ├── camera_color_frame
│   │   └── camera_color_optical_frame
│   └── camera_depth_frame
│       └── camera_depth_optical_frame
└── laser
```

### 5.2 External transforms

  Parent         Child           Translation     Rotation
  -------------- --------------- --------------- -----------------
  `bench_link`   `camera_link`   `(0, 0, 0)` m   `(0, 0, 0)` rad
  `bench_link`   `laser`         `(0, 0, 0)` m   `(0, 0, 0)` rad

Because both external transforms are identity transforms, the current
graph mathematically places the camera and LiDAR frame origins at the
same position and orientation. This is a software placeholder, not a
statement about physical mounting geometry.

`bench_link` is a temporary bench reference, not the UAV body frame. The
eventual vehicle architecture requires a defined `base_link` and
measured sensor mounting transforms.

## 6. Persistent TF implementation

The transforms were integrated into the existing `sensor_node` package
so they can be launched from configuration.

### 6.1 Configuration file

Location: `~/sensor_ws/src/sensor_node/config/sensor_frames.yaml`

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

The YAML defines the parent frame, child frame names, translations in
metres, and roll/pitch/yaw in radians.

### 6.2 Launch file

Location: `~/sensor_ws/src/sensor_node/launch/sensor_tf.launch.py`

``` python
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from pathlib import Path
import yaml


def generate_launch_description():
    config_path = (
        Path(get_package_share_directory("sensor_node"))
        / "config" / "sensor_frames.yaml"
    )

    with open(config_path, "r", encoding="utf-8") as config_file:
        config = yaml.safe_load(config_file)["sensor_frames"]

    parent = config["parent_frame"]
    nodes = []

    for sensor_name in ("camera", "lidar"):
        sensor = config[sensor_name]
        translation = sensor["translation"]
        rotation = sensor["rotation"]

        nodes.append(
            Node(
                package="tf2_ros",
                executable="static_transform_publisher",
                name=f"{sensor_name}_bench_tf",
                arguments=[
                    "--x", str(translation["x"]),
                    "--y", str(translation["y"]),
                    "--z", str(translation["z"]),
                    "--roll", str(rotation["roll"]),
                    "--pitch", str(rotation["pitch"]),
                    "--yaw", str(rotation["yaw"]),
                    "--frame-id", parent,
                    "--child-frame-id", sensor["child_frame"],
                ],
                output="screen",
            )
        )

    return LaunchDescription(nodes)
```

The launch file reads the installed YAML and starts two static transform
publishers:

``` text
camera_bench_tf: bench_link → camera_link
lidar_bench_tf:  bench_link → laser
```

### 6.3 `setup.py` installation configuration

``` python
data_files=[
    ('share/ament_index/resource_index/packages',
        ['resource/' + package_name]),
    ('share/' + package_name, ['package.xml']),
    (os.path.join('share', package_name, 'launch'),
        glob('launch/*.launch.py')),
    (os.path.join('share', package_name, 'config'),
        glob('config/*.yaml')),
],
```

### 6.4 Runtime dependencies added to `package.xml`

``` xml
<exec_depend>launch</exec_depend>
<exec_depend>launch_ros</exec_depend>
<exec_depend>tf2_ros</exec_depend>
<exec_depend>ament_index_python</exec_depend>
<exec_depend>python3-yaml</exec_depend>
```

Existing console scripts were preserved.

### 6.5 Build and launch

Build command:

``` bash
cd ~/sensor_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install --packages-select sensor_node
```

Recorded result: `Summary: 1 package finished`.

Persistent TF launch:

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash
ros2 launch sensor_node sensor_tf.launch.py
```

The launch was successfully executed and reported the expected camera
and LiDAR parent/child relationships. Do not run duplicate manual static
publishers for these same transforms while this launch is active.

## 7. Reproducible startup procedure

Start each subsystem in its own terminal.

### Terminal 1 --- RealSense D455

``` bash
source /opt/ros/humble/setup.bash
ros2 launch realsense2_camera rs_launch.py \
  enable_color:=true \
  enable_depth:=true \
  align_depth.enable:=true
```

### Terminal 2 --- RPLIDAR C1

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash
ros2 launch sllidar_ros2 sllidar_c1_launch.py \
  serial_port:=/dev/ttyUSB0 \
  serial_baudrate:=460800 \
  frame_id:=laser
```

### Terminal 3 --- Persistent TF

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash
ros2 launch sensor_node sensor_tf.launch.py
```

### Terminal 4 --- RViz2

Run in the Jetson desktop terminal inside the Remmina session:

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash
rviz2
```

Load:

``` text
~/sensor_ws/rviz/sensor_fusion_visualization.rviz
```

Set `Fixed Frame` to `bench_link`. Enable:

  ---------------------------------------------------------------------------------------
  RViz display                        Topic
  ----------------------------------- ---------------------------------------------------
  LaserScan                           `/scan`

  RGB Image                           `/camera/camera/color/image_raw`

  Aligned Depth Image                 `/camera/camera/aligned_depth_to_color/image_raw`

  TF                                  TF
  ---------------------------------------------------------------------------------------

RViz2 visualization shows the sensor topics and frame graph together. It
does not establish calibrated camera--LiDAR projection or fused
perception.

## 8. Verification commands

Run after sourcing ROS 2 Humble and the workspace overlay where
required.

### Topic inventory

``` bash
source /opt/ros/humble/setup.bash
ros2 topic list
```

### RGB publication rate

``` bash
ros2 topic hz /camera/camera/color/image_raw
```

### LiDAR scan rate

``` bash
ros2 topic hz /scan
```

### LiDAR frame ID

``` bash
ros2 topic echo /scan --once
```

Confirm:

``` yaml
header:
  frame_id: laser
```

### Camera-to-bench transform

``` bash
ros2 run tf2_ros tf2_echo bench_link camera_link
```

### LiDAR-to-bench transform

``` bash
ros2 run tf2_ros tf2_echo bench_link laser
```

### TF graph

``` bash
ros2 run tf2_tools view_frames
```

The command generates `frames.pdf` in the current directory. The
previously generated graph confirmed the expected hierarchy.

> A static-frame diagnostic rate such as `10000 Hz` in TF tooling is not
> the physical sensor sampling rate. Use `ros2 topic hz` on sensor
> topics to measure publication frequency.

## 9. Physical work and calibration still required

The software TF architecture is connected, but physical sensor mounting
geometry has not been measured. The next stage is to replace identity
placeholders with measured transforms and validate them independently.

### 9.1 Define the bench reference frame

1.  Define the physical origin of `bench_link`.
2.  Define positive X, Y, and Z axes.
3.  Document the axis convention and orientation.
4.  Rigidly fixture the D455 and C1 relative to the same reference.
5.  Identify each sensor's ROS frame origin. If using a housing datum,
    measure and account for its offset to the ROS frame origin.

### 9.2 Measure translations

Measure both sensor origins relative to the same bench origin:

\[ {}\^{bench}`\mathbf{t}`{=tex}\_{camera} =
```{=tex}
\begin{bmatrix}x_c\\y_c\\z_c\end{bmatrix}
```
\]

\[ {}\^{bench}`\mathbf{t}`{=tex}\_{lidar} =
```{=tex}
\begin{bmatrix}x_l\\y_l\\z_l\end{bmatrix}
```
\]

Use metres in the YAML configuration.

### 9.3 Measure orientations

Measure each sensor's orientation relative to the same bench axes:

\[ {}\^{bench}`\mathbf{R}`{=tex}*{camera}, `\qquad`{=tex}
{}\^{bench}`\mathbf{R}`{=tex}*{lidar} \]

The YAML accepts roll, pitch, and yaw in radians. Confirm the physical
orientation and coordinate convention before entering values.

Attach the external camera transform to `camera_link`, not directly to
an optical frame; the RealSense driver publishes the internal
link-to-optical relationships.

### 9.4 Update YAML and rebuild

Replace the zero values in `sensor_frames.yaml` with measured numeric
values. The structure is:

``` yaml
sensor_frames:
  parent_frame: bench_link

  camera:
    child_frame: camera_link
    translation:
      x: MEASURED_X
      y: MEASURED_Y
      z: MEASURED_Z
    rotation:
      roll: MEASURED_ROLL
      pitch: MEASURED_PITCH
      yaw: MEASURED_YAW

  lidar:
    child_frame: laser
    translation:
      x: MEASURED_X
      y: MEASURED_Y
      z: MEASURED_Z
    rotation:
      roll: MEASURED_ROLL
      pitch: MEASURED_PITCH
      yaw: MEASURED_YAW
```

These are placeholders, not executable numeric values.

After updating the file, stop the existing TF launch with `Ctrl+C`, then
rebuild:

``` bash
cd ~/sensor_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install --packages-select sensor_node
```

Restart the TF launch:

``` bash
source /opt/ros/humble/setup.bash
source ~/sensor_ws/install/setup.bash
ros2 launch sensor_node sensor_tf.launch.py
```

Verify both transforms with `tf2_echo` and inspect the geometry in
RViz2.

### 9.5 Independently validate camera--LiDAR extrinsics

-   Use a suitable calibration target or known geometric scene.
-   Compare LiDAR measurements with camera/depth observations.
-   Confirm coordinate-frame conventions.
-   Check relative pose and projected point alignment.
-   Record residual error, repeatability, and measurement uncertainty.

A connected TF tree or visually plausible RViz2 display is not
sufficient evidence of calibrated extrinsics. Do not mark calibration
complete until the measured transform has been independently checked and
residuals/uncertainty documented.

## 10. Current engineering status

  -----------------------------------------------------------------------
  Activity                Status                  Evidence /
                                                  qualification
  ----------------------- ----------------------- -----------------------
  D455 driver             Complete                ROS 2 driver
                                                  operational

  RGB acquisition         Verified                RGB image topic
                                                  observed

  Depth acquisition       Verified                Depth image topic
                                                  observed

  Depth aligned to color  Enabled / verified      Aligned-depth topic
                                                  observed

  D455 internal TF        Verified                Driver-published
                                                  hierarchy observed

  RPLIDAR SDK and ROS     Built                   SDK and ROS driver
  driver                                          setup completed

  LiDAR `/scan`           Verified                Topic, frame ID and
  acquisition                                     operating parameters
                                                  observed

  RViz2 visualization     Demonstrated            Scan, RGB, aligned
                                                  depth and TF displayed

  `bench_link` reference  Established             Temporary common frame

  Persistent TF launch    Implemented / run       YAML-driven static
                                                  publishers launched

  TF tree verification    Passed                  Expected hierarchy
                                                  observed

  Physical mounting       Pending                 No measured mounting
  measurements                                    values recorded

  Camera--LiDAR extrinsic Pending                 No independent
  calibration                                     residual/uncertainty
                                                  validation recorded

  UAV `base_link`         Pending                 `bench_link` remains
  integration                                     temporary
  -----------------------------------------------------------------------

## 11. Engineering conclusion and next milestone

The Camera + LiDAR software integration baseline is operational at the
level of sensor acquisition, ROS topic publication, TF connectivity, and
visualization. The persistent TF configuration is implemented in the
existing `sensor_node` package and has been built and launched
successfully.

The integration is **not yet a calibrated geometric sensor rig**. The
identity transforms are explicit placeholders. Physical sensor mounting
measurements, camera--LiDAR extrinsic validation, and migration from the
temporary bench reference to a vehicle `base_link` remain outstanding.

### Recommended next engineering gate

1.  Freeze the current working software baseline.
2.  Rigidly fixture the D455 and RPLIDAR C1.
3.  Define and document the bench coordinate axes.
4.  Measure both sensor poses relative to the same origin.
5.  Update `sensor_frames.yaml` with measured values.
6.  Rebuild, relaunch, and verify the TF tree.
7.  Perform quantitative camera--LiDAR extrinsic validation.
8.  Record residuals, repeatability, and uncertainty.

Only after this gate should the transform set be promoted from bench
integration configuration to calibrated sensor geometry.

------------------------------------------------------------------------

**Document basis:** Recorded Camera + LiDAR implementation details and
verification results from the project work. No tests beyond those
recorded are claimed.