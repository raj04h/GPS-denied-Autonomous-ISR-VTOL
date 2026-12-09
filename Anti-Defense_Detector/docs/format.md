# <Title>

## Objective
What are we trying to accomplish?

## Dataflow
How does information move through the system?

## Procedure
Exact implementation/setup procedure.

## Configuration
Versions, parameters, paths, environment variables, etc.

## Validation
Tests performed and expected vs. actual results.

## Result
PASS / FAIL / PARTIAL, with the verified state.

## Problems & Limitations
Failures encountered and how they were resolved.
What is not yet verified or supported.

## Summary
Concise final engineering state and significance.

## Next Step
What should be done next?


source /opt/ros/humble/setup.bash
source ~/Autonomous-ISR-VTOL/ros_WS/install/setup.bash

ros2 launch sensor_node sensor_management.launch.py

ros2 launch realsense2_camera rs_launch.py \
    enable_color:=true \
    enable_depth:=true \
    enable_infra1:=false \
    enable_infra2:=false \
    enable_gyro:=true \
    enable_accel:=true

source /opt/ros/humble/setup.bash

source /opt/ros/humble/setup.bash
python3 ~/strix_imu_test.py


ros2 run mavros mavros_node \
  --ros-args \
  -r __ns:=/uas1 \
  -p fcu_url:=/dev/serial/by-id/usb-ArduPilot_Zerodrag_Strix_R0.1_310032001551343131393036-if00:115200 \
  -p fcu_protocol:=v2.0 \
  -p tgt_system:=1 \
  -p tgt_component:=1 \
  --params-file /opt/ros/humble/share/mavros/launch/apm_config.yaml

  ros2 pkg executables sensor_node
  
cd ~/Autonomous-ISR-VTOL/ros_WS
source install/setup.bash
ros2 launch sensor_node sensor_management.launch.py




ros2 param dump /camera/camera



D-1	Existing implementation audit	Closed
D-2	Sensor health monitoring and fault verification	In progress
D-3	Dataset integrity and offline replay	Pending
D-4	Integration, acceptance testing and closure	Pending
