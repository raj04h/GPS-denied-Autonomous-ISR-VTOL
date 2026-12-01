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

ros2 param dump /camera/camera