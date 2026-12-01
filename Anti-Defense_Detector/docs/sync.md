Allan Deviation is a statistical tool used to analyze how the noise behaves at different time scales.

SM-C.3 — IMU calibration workflow
1. Stage 1 — Sensor identification and configuration audit
   
   Identify the actual IMU IC, sensor range, sampling configuration, internal calibration and firmware compensation.
2. Stage 2 — Gyroscope bias calibration
   
   Estimate stationary zero-rate bias and its temperature dependence.
3. Stage 3 — Accelerometer calibration
   
   Estimate bias, scale factors and cross-axis misalignment using known gravity orientations.
4. Stage 4 — Noise characterization
   
   Calculate Allan deviation, angle random walk, velocity random walk and bias stability where the dataset supports them.
5. Stage 5 — Temperature characterization
   
   Quantify gyro and accelerometer bias changes over the intended operating temperature range.
6. Stage 6 — Independent validation
   
   Compare calibration results against held-out measurements and verify the ROS 2 output.
   

1. Keep IMU stationary for several hours
          ↓
2. Record gyro and accel data
          ↓
3. Compute Allan Deviation
          ↓
4. Extract:
      - ARW
      - Bias Instability
      - VRW
      - Accel Bias Instability
          ↓
5. Convert into:
      gyro_noise_density
      gyro_random_walk
      acc_noise_density
      acc_random_walk
          ↓
6. Put these values into:
      VINS-Fusion
      OpenVINS
      ORB-SLAM3
      ROS2 VIO


Calibration execution priorities
1. Priority 1 — SM-C.3
   Start here
   
   Finish IMU characterization using the existing stationary dataset first.
   - Gyroscope bias stability and Allan deviation.
   - Accelerometer bias and scale-factor validation.
   - Physical axis identification.
   - Noise parameter estimation.
2. Priority 2 — SM-C.5
   
   Establish camera and IMU spatial extrinsics.
   - Identify the D455 camera reference.
   - Identify the Strix physical IMU and its axes.
   - Measure both relative to bench_link.
   - Calculate camera-to-IMU transformation.
3. Priority 3 — SM-B
   
   Complete camera-IMU temporal synchronization.
   - Timestamp semantics.
   - Clock-domain mapping.
   - Temporal offset.
   - Drift and synchronization validation.
4. Priority 4 — SM-C.2
   
   Independently validate camera calibration.
   - RGB and depth reprojection checks.
   - Intrinsic consistency.
   - RGB-depth extrinsic validation.
5. Priority 5 — SM-C.6
   
   Integrated calibration acceptance.
   - Spatial and temporal consistency.
   - Transform validation.
   - Uncertainty documentation.
   - Controlled VIO dataset validation.

2. Detailed remaining-work matrix
Workstream	Remaining work	Priority
SM-C.1	Verify calibration inventory and preserve factory parameters	P2
SM-C.2	Independent camera calibration validation	P4
SM-C.3	IMU bias, noise, scale factor and axis characterization	P1
SM-C.4	Close coordinate convention and physical-frame inventory	P2
SM-C.5	Camera-IMU spatial extrinsics	P2
SM-B	Camera-IMU temporal synchronization	P3
SM-C.6	Integrated calibration acceptance	P5