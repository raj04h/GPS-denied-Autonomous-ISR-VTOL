from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
from pathlib import Path
import yaml


def generate_launch_description():
    config_path = (
        Path(get_package_share_directory("sensor_node"))
        / "config"
        / "sensor_frames.yaml"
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
