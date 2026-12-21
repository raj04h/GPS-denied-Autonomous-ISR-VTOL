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

## RealSense cam node
```bash
source /opt/ros/humble/setup.bash
source ~/UAV_V2/ros_ws/install/setup.bash

ros2 launch realsense2_camera rs_launch.py \
    enable_color:=true \
    enable_depth:=true \
    enable_infra1:=false \
    enable_infra2:=false \
    enable_gyro:=true \
    enable_accel:=true
```

### FCU MAVROS node
```bash
source /opt/ros/humble/setup.bash
source ~/UAV_V2/ros_ws/install/setup.bash

ros2 run mavros mavros_node \
  --ros-args \
  -r __ns:=/uas1 \
  -p fcu_url:=/dev/serial/by-id/usb-ArduPilot_DAKEFPVH743_SLIM_440035001951333332383335-if00:115200 \
  -p fcu_protocol:=v2.0 \
  -p tgt_system:=1 \
  -p tgt_component:=1 \
  --params-file /opt/ros/humble/share/mavros/launch/apm_config.yaml

ros2 service call /uas1/set_message_interval \
mavros_msgs/srv/MessageInterval \
"{message_id: 27, message_rate: 50.0}"

```



### RPLiDAR Node
```bash
source /opt/ros/humble/setup.bash
source ~/UAV_V2/ros_ws/install/setup.bash

ros2 launch sllidar_ros2 sllidar_c1_launch.py \
serial_port:=/dev/serial/by-id/usb-Silicon_Labs_CP2102N_USB_to_UART_Bridge_Controller_f609da89cd73ef11b2a1d18c8fcc3fa0-if00-port0 \
serial_baudrate:=460800 \
frame_id:=laser
```

### GCS Connection
```bash
ros2 service call /uas1/mavros_router/add_endpoint \
mavros_msgs/srv/EndpointAdd \
"{url: 'udp://0.0.0.0:14555@192.168.55.100:14550', type: 1}"
```

### Sensor Management
```bash
source /opt/ros/humble/setup.bash
source ~/UAV_V2/ros_ws/install/setup.bash

ros2 launch sensor_node sensor_management.launch.py
```

### USPV Dash
```bash
source /opt/ros/humble/setup.bash
source ~/UAV_V2/ros_ws/install/setup.bash

ros2 run uspv_node uspv_dashboard
```

