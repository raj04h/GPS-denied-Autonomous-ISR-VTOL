from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        Node(
            package='sensor_node',
            executable='sensor_health_monitor',
            name='sensor_health_monitor',
            output='screen',
            parameters=[{
                'rgb_topic': '/camera/camera/color/image_raw',
                'depth_topic': '/camera/camera/depth/image_rect_raw',
                'imu_topic': '/uas1/imu/data_raw',

                'expected_camera_rate_hz': 15.0,
                'expected_imu_rate_hz': 50.0,
                'stale_after_s': 1.0,
                'publish_rate_hz': 1.0,
            }],
        ),
    ])
