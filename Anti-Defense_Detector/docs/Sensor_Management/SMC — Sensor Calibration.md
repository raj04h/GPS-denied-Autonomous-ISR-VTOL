# SM-C — Calibration and Coordinates

**Project:** Autonomous AI  
**Workstream:** Sensor Management — SM-C  
**Platform baseline:** Jetson Orin NX · Ubuntu 22.04 · ROS 2 Humble · Intel RealSense D455 · ZeroDrag Strix H7 (STM32H743)  
**Document status:** Engineering procedure and evidence summary  
**Calibration acceptance:** Pending completion of the open validation requirements.

---

## 1. Purpose and scope

SM-C establishes and validates camera and IMU calibration parameters and coordinate relationships. It is divided into six parts:

| ID | Subpart | Responsibility |
|---|---|---|
| C.1 | Camera Calibration Inventory | RGB/Depth intrinsics, distortion, depth scale, RGB–Depth extrinsics and ROS CameraInfo. |
| C.2 | Camera Calibration Consistency Review | Compare RealSense SDK calibration with ROS calibration representations. |
| C.3 | IMU Calibration & Characterization | Accelerometer/gyro bias, scale, noise, axis mapping and stability. |
| C.4 | Coordinate-Frame Inventory | Camera, optical, IMU, body and bench frames and their relationships. |
| C.5 | Camera–IMU Extrinsic Calibration | Establish and validate the rigid camera-to-IMU transformation. |
| C.6 | Calibration and Coordinate Acceptance | Consolidate evidence, validate spatial/temporal consistency, document uncertainty and issue acceptance record. |

**Engineering distinction:** Retrieving a parameter does not independently validate its physical accuracy. A connected TF tree does not prove that its transforms represent measured physical geometry.

## 2. System baseline and known interfaces

| Item | Baseline |
|---|---|
| Main computer | NVIDIA Jetson Orin NX |
| OS / middleware | Ubuntu 22.04 / ROS 2 Humble |
| RGB-D camera | Intel RealSense D455 |
| Flight controller | ZeroDrag Strix H7 R0.2 |
| FCU MCU | STM32H743 |
| IMU topic | `/uas1/mavros/imu/data_raw` |
| IMU message type | `sensor_msgs/msg/Imu` |
| Approximate IMU rate | 50 Hz |
| Main workspace | `/mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL` |
| Camera + LiDAR bench workspace | `~/sensor_ws` |

The Strix specification identifies dual ICM42688P devices. Do not assume both physical IMUs are independently exposed in the current ROS stream unless interface evidence confirms this. The D455 onboard IMU is distinct from the Strix/MAVROS IMU stream characterized in this work.

If `orientation_covariance[0] = -1`, orientation is unavailable in that raw IMU message. Do not interpret an identity quaternion as measured orientation.

Keep physical PCB axes, native IMU package axes, firmware/MAVLink axes, ROS message frame and TF frame convention distinct.

---

# 3. C.1 — Camera Calibration Inventory

## 3.1 Objective

Collect and preserve the active D455 calibration information:

- RGB and Depth resolutions and frame rates.
- RGB and Depth intrinsic matrices: \(f_x, f_y, c_x, c_y\).
- Distortion models and coefficients.
- Depth scale.
- RGB–Depth extrinsic parameters.
- ROS CameraInfo frame IDs and calibration fields.
- Device serial number and firmware version.

## 3.2 Verify the RealSense device

```bash
lsusb
rs-enumerate-devices
rs-enumerate-devices -c
dpkg -l | grep -i realsense
```

`rs-enumerate-devices -c` retrieves detailed calibration and stream information. If a CLI version option is unsupported, use the package query above.

## 3.3 Inspect ROS camera topics

```bash
ros2 topic list | grep camera

ros2 topic echo /camera/camera/color/camera_info --once
ros2 topic echo /camera/camera/depth/camera_info --once

# Optional: only if this aligned CameraInfo topic exists.
ros2 topic echo /camera/camera/aligned_depth_to_color/camera_info --once

ros2 topic type /camera/camera/color/image_raw
ros2 topic type /camera/camera/depth/image_rect_raw
```

## 3.4 Check active stream rates

```bash
ros2 topic hz /camera/camera/color/image_raw
ros2 topic hz /camera/camera/depth/image_rect_raw

# Optional, if aligned Depth is enabled.
ros2 topic hz /camera/camera/aligned_depth_to_color/image_raw
```

Record the active stream profile and resolution with every calibration capture.

## 3.5 Retrieve depth scale through the SDK

```bash
python3 - <<'PY'
import pyrealsense2 as rs

ctx = rs.context()
for dev in ctx.query_devices():
    print("Device:", dev.get_info(rs.camera_info.name))
    print("Serial:", dev.get_info(rs.camera_info.serial_number))

    for sensor in dev.query_sensors():
        print("Sensor:", sensor.get_info(rs.camera_info.name))
        if sensor.is_depth_sensor():
            print("Depth scale:",
                  sensor.as_depth_sensor().get_depth_scale(),
                  "m/unit")
PY
```

If Python bindings are unavailable:

```bash
python3 -m pip show pyrealsense2
```

## 3.6 Save C.1 evidence

```bash
mkdir -p ~/SM-C_EVIDENCE/C1_Camera_Inventory

rs-enumerate-devices -c \
  | tee ~/SM-C_EVIDENCE/C1_Camera_Inventory/realsense_calibration.txt

ros2 topic echo /camera/camera/color/camera_info --once \
  > ~/SM-C_EVIDENCE/C1_Camera_Inventory/rgb_camera_info.yaml

ros2 topic echo /camera/camera/depth/camera_info --once \
  > ~/SM-C_EVIDENCE/C1_Camera_Inventory/depth_camera_info.yaml
```

## 3.7 Existing evidence and disposition

The project has collected D455 factory RGB/Depth intrinsics, distortion coefficients, depth scale and RGB–Depth extrinsic information, and reviewed ROS CameraInfo. The recorded depth scale was approximately `0.001 m/depth unit`; confirm it against the active device/profile before treating it as the current runtime value.

**Status:** Inventory established. Final controlled consolidation of the active configuration remains required.

---

# 4. C.2 — Camera Calibration Consistency Review

## 4.1 Objective

Compare the RealSense SDK calibration representation against active ROS CameraInfo. Compare RGB/Depth intrinsics, distortion, depth scale, RGB–Depth extrinsics, resolution and stream profile. Only compare parameters from matching active profiles.

## 4.2 Save SDK and ROS calibration

```bash
mkdir -p ~/SM-C_EVIDENCE/C1_Camera_Inventory

rs-enumerate-devices -c \
  > ~/SM-C_EVIDENCE/C1_Camera_Inventory/sdk_calibration.txt

ros2 topic echo /camera/camera/color/camera_info --once \
  > ~/SM-C_EVIDENCE/C1_Camera_Inventory/ros_rgb_camera_info.yaml

ros2 topic echo /camera/camera/depth/camera_info --once \
  > ~/SM-C_EVIDENCE/C1_Camera_Inventory/ros_depth_camera_info.yaml
```

## 4.3 Extract ROS CameraInfo values

```bash
python3 - <<'PY'
import yaml
from pathlib import Path

files = {
    "RGB": "~/SM-C_EVIDENCE/C1_Camera_Inventory/ros_rgb_camera_info.yaml",
    "DEPTH": "~/SM-C_EVIDENCE/C1_Camera_Inventory/ros_depth_camera_info.yaml",
}

for name, path in files.items():
    d = yaml.safe_load(Path(path).expanduser().read_text())
    k = d.get("k", [])
    print(f"\\n--- {name} ---")
    print("Resolution:", d.get("width"), "x", d.get("height"))
    print("Frame:", d.get("header", {}).get("frame_id"))
    print("Distortion model:", d.get("distortion_model"))
    print("D:", d.get("d"))
    print("K:", k)
    print("R:", d.get("r"))
    print("P:", d.get("p"))
    if len(k) == 9:
        print("fx, fy, cx, cy:", k[0], k[4], k[2], k[5])
PY
```

The intrinsic matrix is:

\[
K =
\begin{bmatrix}
f_x & 0 & c_x\\
0 & f_y & c_y\\
0 & 0 & 1
\end{bmatrix}
\]

## 4.4 Comparison record

| Parameter | SDK value | ROS value | Difference |
|---|---:|---:|---:|
| RGB \(f_x\) | Record | Record | Calculate |
| RGB \(f_y\) | Record | Record | Calculate |
| RGB \(c_x,c_y\) | Record | Record | Calculate |
| Depth \(f_x,f_y\) | Record | Record | Calculate |
| Depth \(c_x,c_y\) | Record | Record | Calculate |
| Distortion | Record | Record | Compare |
| Depth scale | Record | Record if available | Compare |
| RGB–Depth extrinsics | Record | Record if available | Compare |

## 4.5 Existing finding and remaining validation

The recorded RGB focal-length comparison showed an approximately **0.63-pixel difference** between SDK and ROS representations. Confirm that both values refer to the same active resolution, stream profile and calibration state.

Remaining:
- Resolve and document the RGB intrinsic discrepancy.
- Perform independent RGB reprojection validation.
- Perform independent Depth accuracy validation.
- Validate RGB–Depth extrinsics independently.
- Record residual errors and uncertainty.

**Status:** SDK/ROS comparison performed. Independent camera calibration validation remains open.

---

# 5. C.3 — IMU Calibration & Characterization

## 5.1 Objective and original checklist

Use existing ROS bags and CSV datasets. Preserve raw data and distinguish exploratory estimates from accepted calibration coefficients.

1. ROS 2 IMU data availability.
2. Sample count and duration.
3. Header timestamp monotonicity.
4. Stationary gyro statistics.
5. Accelerometer statistics.
6. Preliminary Allan analysis.
7. Physical axis mapping.
8. Accelerometer bias and scale calibration.
9. Gyroscope scale-factor calibration.
10. Long-term bias stability.
11. Temperature compensation.

## 5.2 Verify the ROS IMU interface

```bash
cd /mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL

echo $ROS_DISTRO
ros2 topic list | grep imu
ros2 topic type /uas1/mavros/imu/data_raw
ros2 topic echo /uas1/mavros/imu/data_raw --once
ros2 topic hz /uas1/mavros/imu/data_raw
```

Inspect frame ID and covariance:

```bash
ros2 topic echo /uas1/mavros/imu/data_raw --once \
  | grep -A 12 -E 'header:|orientation_covariance:|angular_velocity_covariance:|linear_acceleration_covariance:'
```

The measured publication rate was approximately 50 Hz.

## 5.3 Locate existing datasets

```bash
find data -type f -name "*.db3"
find data -iname "*stationary*" -o -iname "*imu*"

ls -lah data/sm03_imu_test/
ls -lah data/smc3_imu_datasets/sm03_imu_test/

find data -type d -name "SM-C3_NEW_ACCEL_DATA"
find data -type f -name "gyro_x_trial_01.csv"
```

## 5.4 Inspect stationary ROS bag metadata

```bash
ros2 bag info data/sm03_imu_test/strix_stationary_60s
ros2 bag info data/sm03_imu_test/strix_stationary_clean_120s
```

Existing verified recordings:

| Dataset | Messages | Actual duration |
|---|---:|---:|
| `strix_stationary_60s` | 2,031 | 40.6527 s |
| `strix_stationary_clean_120s` | 6,880 | 137.7580 s |

Folder names are not authoritative recording durations; use bag metadata and timestamp evidence.

## 5.5 Inspect the accelerometer analysis script and outputs

```bash
find . -type f -name "smc3_accel_dataset_analysis.py"
python3 smc3_accel_dataset_analysis.py --help
```

If `--help` is not implemented:

```bash
grep -nE "ArgumentParser|add_argument|argparse|output|input|glob" \
  smc3_accel_dataset_analysis.py
```

Use only the arguments implemented by the script; do not assume argument names.

Existing output directory:

```text
data/strix/SMC3_Accel_Analysis/
```

Inspect outputs:

```bash
ls -lah data/strix/SMC3_Accel_Analysis/
cat data/strix/SMC3_Accel_Analysis/analysis_summary.txt

column -s, -t data/strix/SMC3_Accel_Analysis/position_summary.csv | less -S
column -s, -t data/strix/SMC3_Accel_Analysis/recording_statistics.csv | less -S
column -s, -t data/strix/SMC3_Accel_Analysis/sample_quality.csv | less -S
column -s, -t data/strix/SMC3_Accel_Analysis/window_statistics.csv | less -S
```

## 5.6 Inspect six-position accelerometer recordings

```bash
find data/SM-C3_NEW_ACCEL_DATA -maxdepth 3 -type f
find data/SM-C3_NEW_ACCEL_DATA -type f | wc -l

find data/SM-C3_NEW_ACCEL_DATA -type f -name "*.csv" \
  -exec sh -c 'echo "--- $1"; head -n 2 "$1"' _ {} \\;

find data/SM-C3_NEW_ACCEL_DATA -type f \
  | grep -E 'P0|P1|P2|P3|P4|P5'
```

Existing evidence comprises 18 recordings across six nominal positions P0–P5, three recordings per position. **Do not repeat the completed physical six-direction axis-mapping experiment.**

## 5.7 Existing accelerometer characterization

Existing combined analysis:

- 37,662 valid accelerometer samples.
- 158 five-second windows.
- All 18 bags readable/deserialized.
- No invalid accelerometer samples in the previous quality analysis.
- Direction matrix rank 3.
- Affine design rank 4.
- Condition number approximately 1.762.
- Opposing nominal pair angles approximately 173.4–173.9 degrees.

Exploratory sphere-fit results:

| Parameter | Estimate |
|---|---:|
| Bias X | +0.05009828 m/s² |
| Bias Y | −0.37636823 m/s² |
| Bias Z | −0.03660693 m/s² |
| Radius | 9.79253567 m/s² |
| Residual RMS | 0.01386065 m/s² |
| Maximum residual | 0.01754426 m/s² |

These results are provisional. The measurements do not independently establish the absolute gravity reference, full 3D cross-axis correction or validated scale factors. P4_R3 contains multiple orientations/transitions and must not be treated as one stationary pose.

## 5.8 Inspect gyro rotation trial

Use the actual path returned by `find`:

```bash
head -n 5 data/gyro_x_trial_01.csv
wc -l data/gyro_x_trial_01.csv

python3 - <<'PY'
import pandas as pd

path = "data/gyro_x_trial_01.csv"
df = pd.read_csv(path)
print("Shape:", df.shape)
print("Columns:", df.columns.tolist())
print(df.head())
print(df.describe())
PY
```

Existing trial evidence:

- 9,825 samples.
- Duration approximately 196.7115 seconds.
- Median sample rate approximately 49.88 Hz.
- Seven columns.
- Strictly monotonic timestamps.

Stationary bias over the 50–60 s interval:

| Axis | Mean bias (rad/s) | Standard deviation (rad/s) |
|---|---:|---:|
| X | −0.006354 | 0.000479 |
| Y | +0.000116 | 0.000321 |
| Z | +0.000274 | 0.000446 |

The exploratory comparison produced approximately 13.99 degrees integrated gyro rotation and 15.47 degrees gravity-vector endpoint change. The resulting ratio, approximately 1.1056, is not an accepted scale-factor correction. There was no independent angular reference, and the trial cannot isolate scale-factor error.

## 5.9 Physical axis mapping record

The physical signed-axis mapping experiment is complete.

\[
R_{\text{reported}\leftarrow PCB}
\approx
\begin{bmatrix}
1&0&0\\
0&-1&0\\
0&0&-1
\end{bmatrix}
\]

PCB physical convention:

- +X: toward drone tail; −X: toward open V/front.
- +Y: LED side / drone right; −Y: STM32 IC side / left.
- +Z: inward/down through PCB; −Z: outward/component side.

This is the documented preliminary physical signed-axis mapping. Fine angular alignment and independent firmware/MAVROS transform verification are separate questions. Do not repeat the six-direction mapping experiment.

## 5.10 Inspect stationary CSV exports

Existing directory:

```text
data/SMC3_LongTermBias_Analysis/
```

```bash
ls -lah data/SMC3_LongTermBias_Analysis/
head -n 3 data/SMC3_LongTermBias_Analysis/stationary_40s.csv
head -n 3 data/SMC3_LongTermBias_Analysis/stationary_137s.csv
wc -l data/SMC3_LongTermBias_Analysis/*.csv
```

Recalculate basic statistics:

```bash
python3 - <<'PY'
import pandas as pd
from pathlib import Path

files = [
    Path("data/SMC3_LongTermBias_Analysis/stationary_40s.csv"),
    Path("data/SMC3_LongTermBias_Analysis/stationary_137s.csv"),
]

for path in files:
    df = pd.read_csv(path)
    print("\\n", path, "rows:", len(df))

    gyro = ["gyro_x_rad_s", "gyro_y_rad_s", "gyro_z_rad_s"]
    accel = ["accel_x_m_s2", "accel_y_m_s2", "accel_z_m_s2"]

    print("\\nGyroscope:")
    print(df[gyro].agg(["mean", "std", "min", "max"]).T)

    print("\\nAccelerometer:")
    print(df[accel].agg(["mean", "std", "min", "max"]).T)

    if "header_timestamp_ns" in df:
        dt = df["header_timestamp_ns"].diff().dropna() * 1e-9
        print("\\nHeader timestamp intervals:")
        print(dt.describe())
        print("Median rate:", 1.0 / dt.median(), "Hz")
PY
```

## 5.11 Inspect Allan-analysis implementations

```bash
find . -type f \
  \\( -iname "*allan*" -o -iname "*gyro*" -o -iname "*imu*analysis*" \\)

grep -RniE \
  "allan|overlapping|angle random walk|bias instability|rate random walk" \
  . --include="*.py"
```

The existing approximately 137.76-second stationary dataset supports preliminary characterization. Its duration and timestamp irregularities do not support acceptance of all long-term noise coefficients.

## 5.12 Verify dataset integrity

```bash
sha256sum \
  data/sm03_imu_test/strix_stationary_60s/*.db3 \
  data/sm03_imu_test/strix_stationary_clean_120s/*.db3
```

Compare duplicate longer-session copies:

```bash
sha256sum \
  data/sm03_imu_test/strix_stationary_clean_120s/*.db3 \
  data/smc3_imu_datasets/sm03_imu_test/strix_stationary_clean_120s/*.db3
```

Matching SHA-256 hashes establish byte-identical files.

## 5.13 Long-term bias stability findings

The two stationary sessions were 40.6527 seconds and 137.7580 seconds. The data showed time-varying noise and transient gyro/accelerometer disturbances. The longer session showed changing gyro Y noise and a smaller late-interval gyro Z mean than the earlier interval. The cause was not established.

Limitations:

- Longest recording only approximately 137.76 seconds.
- Only two sessions.
- Transient disturbances and changing noise levels.
- No synchronized temperature data.
- No controlled environmental conditions documented.
- No extended Allan stability evidence.
- No validated long-term drift rate or permanent bias coefficient.

Temperature compensation remains deferred to V2.

## 5.14 C.3 status

| Requirement | Status |
|---|---|
| ROS 2 IMU availability | Verified |
| Sample count and duration | Verified |
| Header timestamp monotonicity | Verified with caveats |
| Stationary gyro statistics | Calculated |
| Accelerometer statistics | Calculated |
| Preliminary Allan analysis | Provisional |
| Physical axis mapping | Experiment complete |
| Accelerometer bias and scale | Provisionally characterized; calibration not accepted |
| Gyroscope scale factor | Provisionally characterized; independent validation pending |
| Long-term bias stability | Provisionally characterized; not accepted |
| Temperature compensation | Deferred to V2 |

**C.3 conclusion:** Characterization is substantially established, but numerical calibration acceptance remains open.

---

# 6. C.4 — Coordinate-Frame Inventory

## 6.1 Objective

Document camera, optical, IMU, body and temporary bench frames. Separate software TF relationships from physically measured mounting transforms.

## 6.2 Inspect TF topics and static transforms

```bash
ros2 topic list | grep tf
ros2 topic echo /tf_static --once
```

Inspect dynamic transforms when required:

```bash
ros2 topic echo /tf
```

## 6.3 Identify the IMU frame ID

```bash
ros2 topic echo /uas1/mavros/imu/data_raw --once
```

Record the exact `header.frame_id`. Do not assume it is `base_link` or `strix_imu_link`.

## 6.4 Generate the TF graph

```bash
ros2 run tf2_tools view_frames
find . -name "frames.pdf"
xdg-open frames.pdf
```

## 6.5 Inspect camera optical transforms

```bash
ros2 topic echo /camera/camera/color/camera_info --once

ros2 run tf2_ros tf2_echo camera_link camera_color_optical_frame
ros2 run tf2_ros tf2_echo camera_link camera_depth_optical_frame
```

Inspect bench-to-camera only if the edge exists:

```bash
ros2 run tf2_ros tf2_echo bench_link camera_link
```

## 6.6 Inspect the IMU transform

Use the exact IMU frame ID identified above. Example, only if the frame is confirmed as `strix_imu_link`:

```bash
ros2 run tf2_ros tf2_echo bench_link strix_imu_link
```

If the transform does not exist, record it as missing. Do not publish an arbitrary identity transform.

## 6.7 Inspect the separate camera–LiDAR bench configuration

```bash
cd ~/sensor_ws

find . -type f \
  \\( -name "*sensor*frame*.yaml" -o -name "*tf*.yaml" \\)

grep -RniE \
  "bench_link|camera_link|laser|translation|rotation" \
  src
```

## 6.8 Established frame conventions and limitations

The temporary `bench_link` convention is:

- +X: D455 optical forward.
- +Y: Left.
- +Z: Up.
- Origin: fixed physical datum on the temporary assembly.

The physical location of this origin relative to the D455 and the camera mounting rotation have not been measured. The physical IMU sensing origin must be identified from the actual IMU chip and PCB layout.

The separate camera–LiDAR bench integration established software TF connectivity using identity placeholders:

- `bench_link → camera_link`
- `bench_link → laser`

These are software placeholders, not measured physical extrinsics. They do not complete camera–IMU extrinsics.

**C.4 status:** Frame inventory and software relationships documented. Physical sensor-to-body transforms remain pending.

---

# 7. C.5 — Camera–IMU Extrinsic Calibration

## 7.1 Objective and transformation

Establish the rigid spatial transformation between the D455 camera reference frame and the physical Strix IMU sensing frame.

Required relationships:

\[
{}^{bench}T_{camera}
\]

\[
{}^{bench}T_{imu}
\]

Camera-to-IMU transformation:

\[
{}^{camera}T_{imu}
=
({}^{bench}T_{camera})^{-1}
{}^{bench}T_{imu}
\]

## 7.2 Confirm frame IDs

```bash
ros2 topic echo /camera/camera/color/camera_info --once
ros2 topic echo /camera/camera/depth/camera_info --once
ros2 topic echo /uas1/mavros/imu/data_raw --once
```

Record exact frame IDs. The camera reference frame and optical frame are not interchangeable.

## 7.3 Required physical measurements

| Measurement | Required evidence |
|---|---|
| Bench origin to camera origin | X, Y, Z displacement |
| Camera orientation relative to bench | Measured rotation |
| Bench origin to IMU sensing origin | X, Y, Z displacement |
| IMU orientation relative to bench | Measured rotation |
| Units | Metres and radians |
| Uncertainty | Instrument and method uncertainty |
| Provenance | Date and hardware configuration |

Do not substitute the FC board centre for the physical IMU sensing origin.

## 7.4 Calculate the transform from measured inputs

The following code demonstrates the calculation. Identity inputs are placeholders only, not calibrated sensor values. Replace them with measured rotations and translations before using the result.

```bash
python3 - <<'PY'
import numpy as np

# Replace with measured values.
# R_BC: camera orientation represented in bench coordinates.
# t_BC: camera origin in bench coordinates.
# R_BI: IMU orientation represented in bench coordinates.
# t_BI: IMU origin in bench coordinates.

R_BC = np.eye(3)
t_BC = np.array([0.0, 0.0, 0.0])

R_BI = np.eye(3)
t_BI = np.array([0.0, 0.0, 0.0])

def make_transform(R, t):
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = t
    return T

T_BC = make_transform(R_BC, t_BC)
T_BI = make_transform(R_BI, t_BI)

T_CI = np.linalg.inv(T_BC) @ T_BI

print("Camera-to-IMU transform:")
print(T_CI)

R_CI = T_CI[:3, :3]
print("\\nRotation:")
print(R_CI)
print("\\nTranslation (m):")
print(T_CI[:3, 3])
print("\\nRotation determinant:", np.linalg.det(R_CI))
print("Orthogonality error:",
      np.linalg.norm(R_CI.T @ R_CI - np.eye(3)))
PY
```

## 7.5 Verify in ROS after physical measurement and review

Only after measured values have been reviewed and entered into the correct frame configuration:

```bash
ros2 run tf2_ros tf2_echo camera_link strix_imu_link
ros2 run tf2_tools view_frames
```

Use the actual verified frame names if different. A TF output verifies what software publishes; it does not independently validate the physical measurement.

**C.5 status:** Transformation methodology established. Physical measurements and a validated numerical camera-to-IMU transform are pending.

---

# 8. C.6 — Calibration and Coordinate Acceptance

## 8.1 Objective

Consolidate C.1–C.5 and validate camera calibration, IMU characterization, coordinate frames, camera–IMU extrinsics, SM-B temporal evidence, residual errors and uncertainty.

## 8.2 Create acceptance evidence directories and index

```bash
mkdir -p ~/SM-C_EVIDENCE/C6_Acceptance

cat > ~/SM-C_EVIDENCE/C6_Acceptance/evidence_index.txt <<'EOF'
SM-C CALIBRATION ACCEPTANCE EVIDENCE

C.1 - Camera Calibration Inventory
C.2 - Camera Calibration Consistency
C.3 - IMU Calibration and Characterization
C.4 - Coordinate Frame Inventory
C.5 - Camera-IMU Extrinsic Calibration
C.6 - Integrated Calibration Acceptance

Each section must contain:
- Source dataset or command output
- Date and configuration
- Analysis method
- Numerical results
- Uncertainty or limitations
- Acceptance status
EOF
```

## 8.3 Check evidence availability

```bash
find ~/SM-C_EVIDENCE -type f -printf '%p\\n'

ls -lah \
  /mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL/data/strix/SMC3_Accel_Analysis/

ls -lah \
  /mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL/data/SMC3_LongTermBias_Analysis/

ls -lah ~/SM-C_EVIDENCE/C1_Camera_Inventory/
```

## 8.4 Verify camera inputs

```bash
ros2 topic echo /camera/camera/color/camera_info --once
ros2 topic echo /camera/camera/depth/camera_info --once
```

Confirm active resolution, intrinsic matrix, distortion, frame IDs and SDK consistency. Independent validation remains necessary.

## 8.5 Verify IMU baseline

```bash
ros2 topic hz /uas1/mavros/imu/data_raw
ros2 topic echo /uas1/mavros/imu/data_raw --once

ros2 bag info \
  /mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL/data/sm03_imu_test/strix_stationary_clean_120s
```

Review message count, actual duration, sample rate, timestamp continuity, statistics and limitations.

## 8.6 Verify coordinate-frame relationships

```bash
ros2 run tf2_tools view_frames
ros2 run tf2_ros tf2_echo bench_link camera_link
ros2 run tf2_ros tf2_echo camera_link camera_color_optical_frame
```

Inspect the IMU relationship only if it has been physically measured and configured:

```bash
ros2 run tf2_ros tf2_echo bench_link strix_imu_link
```

## 8.7 Inspect SM-B temporal evidence

```bash
ros2 topic list | grep -E "timesync|time_reference|imu|camera"

ros2 topic echo /uas1/mavros/timesync_status
ros2 topic echo /uas1/mavros/time_reference --once
```

Distinguish sensor measurement timestamps, ROS header timestamps, host arrival timestamps, clock-domain mapping, camera exposure/measurement time and IMU measurement time.

RGB–Depth software association is not camera–IMU hardware synchronization. TIMESYNC RTT is not camera–IMU measurement-time accuracy.

The existing October 26 capture did not contain the IMU measurement topic required to calculate camera–IMU alignment error. Do not enter assumed synchronization accuracy into the acceptance report.

## 8.8 Generate evidence hashes

```bash
find ~/SM-C_EVIDENCE -type f -exec sha256sum {} \\; \
  > ~/SM-C_EVIDENCE/C6_Acceptance/evidence_sha256.txt

cd /mnt/nvme0n1p6/HRaj_WS/Autonomous-ISR-VTOL

sha256sum \
  data/sm03_imu_test/strix_stationary_clean_120s/*.db3 \
  > ~/SM-C_EVIDENCE/C6_Acceptance/stationary_dataset_sha256.txt

find data/SM-C3_NEW_ACCEL_DATA -type f -name "*.csv" \
  -exec sha256sum {} \\; \
  > ~/SM-C_EVIDENCE/C6_Acceptance/accelerometer_dataset_sha256.txt
```

## 8.9 Create acceptance status record

```bash
cat > ~/SM-C_EVIDENCE/C6_Acceptance/acceptance_status.txt <<'EOF'
SM-C ACCEPTANCE STATUS

C.1 - Camera Calibration Inventory
Status: Inventory established
Open: Active configuration consolidation

C.2 - Camera Calibration Consistency
Status: SDK and ROS comparison performed
Open: Independent reprojection and RGB-Depth validation

C.3 - IMU Calibration and Characterization
Status: Characterization substantially established
Open: Numerical calibration acceptance, scale validation,
      long-term stability and covariance validation
Note: Physical axis mapping experiment completed

C.4 - Coordinate Frame Inventory
Status: Frame inventory and software relationships documented
Open: Physical sensor-to-body transforms

C.5 - Camera-IMU Extrinsic Calibration
Status: Methodology established
Open: Physical measurements and validated numerical transform

C.6 - Integrated Calibration Acceptance
Status: Pending
Open: Independent validation, spatial and temporal consistency,
      uncertainty and final acceptance report
EOF

cat ~/SM-C_EVIDENCE/C6_Acceptance/acceptance_status.txt
```

## 8.10 C.6 acceptance dependencies

C.6 cannot be accepted until the applicable evidence exists for:

- Independent camera calibration validation.
- Accepted IMU numerical calibration and noise characterization.
- Measured physical sensor-to-body transforms.
- Validated camera-to-IMU spatial extrinsics.
- Camera–IMU temporal synchronization evidence from SM-B.
- Documented uncertainty and residual errors.
- Integrated validation using a controlled dataset.

**C.6 status:** Acceptance framework and evidence inventory established. Integrated calibration acceptance remains pending.

---

# 9. Consolidated SM-C status

| Subpart | Current status | Remaining work |
|---|---|---|
| C.1 — Camera Calibration Inventory | Inventory established | Consolidate active stream configuration |
| C.2 — Camera Calibration Consistency | Comparison performed | Independent reprojection and RGB–Depth validation |
| C.3 — IMU Calibration & Characterization | Characterization substantially established | Numerical calibration acceptance and independent validation |
| C.4 — Coordinate-Frame Inventory | Partially established | Physical sensor-to-body transforms |
| C.5 — Camera–IMU Extrinsic Calibration | Methodology established | Physical measurements and validated transform |
| C.6 — Calibration Acceptance | Pending | Integrated spatial/temporal validation and acceptance report |

## 9.1 Overall engineering conclusion

**SM-C characterization and documentation are substantially established, but the complete geometric calibration baseline is not yet accepted.**

The physical IMU axis-mapping experiment is complete and must not be repeated. The remaining major dependencies are independent camera calibration validation, accepted IMU numerical calibration, physical coordinate transforms, camera–IMU extrinsics and camera–IMU temporal evidence from SM-B.

## 9.2 Execution discipline

1. Reuse existing datasets and analysis scripts.
2. Preserve raw ROS bags and original CSVs.
3. Record exact hardware, firmware, stream profile and software configuration.
4. Save command output with the corresponding C.1–C.6 evidence.
5. Distinguish observed values, exploratory estimates and accepted calibration coefficients.
6. Do not create identity transforms to conceal missing physical measurements.
7. Do not mark a subpart accepted solely because its ROS topic or TF frame exists.
8. Keep SM-B temporal synchronization evidence separate but linked as an input to C.6.

---