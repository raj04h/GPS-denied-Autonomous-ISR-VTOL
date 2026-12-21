# UAV_V2

## Project objective

Development of an autonomous UAV for GNSS-denied
navigation, with civilian applications in logistics,
environmental observation and disaster management.

The intended system uses onboard sensing, localization,
prior map information and autonomous navigation.

## Current status

Jetson workspace organization: Validated.
Sensor management software: Existing tests passed.
Physical calibration: Further validation required.
Localization and autonomous navigation: Development pending.

## Active workspace

~/UAV_V2/ros_ws

ROS distribution: Humble
Operating system: Ubuntu 22.04
Platform: NVIDIA Jetson, aarch64

## Active ROS packages

- sensor_node
- sllidar_ros2

## Documentation

- docs/architecture/WORKSPACE_GUIDE.md
- docs/architecture/BACKUP_AND_RECOVERY.md
- docs/technical_reports/JETSON_ORGANIZATION_REPORT.md
- docs/technical_reports/KNOWN_ISSUES.md

## Important rules

Use UAV_V2 as the primary development directory.

Do not modify archived historical source directly.

Do not treat temporary bench transforms as calibrated
sensor extrinsics.

Independent external backup remains deferred.

Resolve system clock issues before collecting new
calibration and synchronization datasets.

Software regression success does not establish
physical sensor accuracy or flight readiness.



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

ros2 service call /uas1/set_message_interval \
mavros_msgs/srv/MessageInterval \
"{message_id: 30, message_rate: 20.0}"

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
ssh -X hraj@192.168.55.1

source /opt/ros/humble/setup.bash
source ~/UAV_V2/ros_ws/install/setup.bash

ros2 run uspv_node uspv_dashboard


python3 -m py_compile src/uspv_node/uspv_node/gui/live_dashboard.py

colcon build --packages-select uspv_node --symlink-install

source install/setup.bash
```

