import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """One command for SLAM in simulation: Gazebo Sim + robot + SLAM Toolbox + RViz.

    Usage:
        ros2 launch articubot_one slam_sim.launch.py
    Then drive with:
        ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r cmd_vel:=cmd_vel_joy
    """

    package_name = 'articubot_one'
    pkg_share = get_package_share_directory(package_name)

    world = LaunchConfiguration('world')
    world_arg = DeclareLaunchArgument(
        'world',
        default_value=os.path.join(pkg_share, 'worlds', 'obstacles.world'),
        description='World to load',
    )

    use_ros2_control = LaunchConfiguration('use_ros2_control')
    use_ros2_control_arg = DeclareLaunchArgument(
        'use_ros2_control',
        default_value='true',
        description='true: gz_ros2_control + diff_drive_controller, false: Gazebo DiffDrive system',
    )

    # Simulation: Gazebo Sim, robot, bridges, controllers, joystick, twist_mux
    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(pkg_share, 'launch', 'launch_sim.launch.py')),
        launch_arguments={'world': world, 'use_ros2_control': use_ros2_control}.items(),
    )

    # SLAM Toolbox (online, asynchronous) in mapping mode
    slam = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('slam_toolbox'), 'launch', 'online_async_launch.py')),
        launch_arguments={
            'slam_params_file': os.path.join(pkg_share, 'config', 'mapper_params_online_async.yaml'),
            'use_sim_time': 'true',
        }.items(),
    )

    # RViz preconfigured for mapping: map, laser scan, robot model, top-down view
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', os.path.join(pkg_share, 'config', 'slam.rviz')],
        parameters=[{'use_sim_time': True}],
        output='screen',
    )

    # Give Gazebo and the controllers time to start before SLAM and RViz
    delayed_slam_and_rviz = TimerAction(period=8.0, actions=[slam, rviz])

    return LaunchDescription([
        world_arg,
        use_ros2_control_arg,
        sim,
        delayed_slam_and_rviz,
    ])