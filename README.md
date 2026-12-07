# AMR: Differential-Drive Mobile Robot in ROS 2 and Gazebo Sim

A differential-drive autonomous mobile robot simulated in **Gazebo Sim (formerly Ignition)** with ROS 2. I migrated it from Gazebo Classic using `ros_gz` and added switchable control modes: `gz_ros2_control` with `diff_drive_controller` (default) or Gazebo's DiffDrive system. It includes a lidar, camera and depth camera, prioritised velocity control with `twist_mux`, keyboard or joystick teleoperation, SLAM mapping and Nav2 navigation.

---

## What I changed (Gazebo Classic → Gazebo Sim)

| Area | Original (Gazebo Classic) | This repo (Gazebo Sim) |
|---|---|---|
| Simulator launch | `gazebo_ros` `gazebo.launch.py` | `ros_gz_sim` `gz_sim.launch.py`, with a `world` launch argument |
| Robot spawning | `gazebo_ros` `spawn_entity.py` | `ros_gz_sim` `create` |
| Drive (default mode) | `gazebo_ros2_control/GazeboSystem` | `gz_ros2_control/GazeboSimSystem` with `diff_drive_controller` and `joint_state_broadcaster` |
| Drive (alternative mode) | `libgazebo_ros_diff_drive.so` | `gz-sim-diff-drive-system`, plus `gz-sim-joint-state-publisher-system` for wheel joint states |
| Control mode selection | Fixed in the launch file | `use_ros2_control` launch argument; controller spawners start only in ros2_control mode |
| Lidar | `ray` sensor + `libgazebo_ros_ray_sensor.so` | `gpu_lidar` sensor publishing on a Gazebo topic |
| Camera / depth camera | `libgazebo_ros_camera.so` | Native Gazebo Sim camera and depth sensors with `gz_frame_id` |
| ROS ↔ Gazebo topics | Handled by the plugins | `ros_gz_bridge` configured in `config/gz_bridge.yaml` (clock, scan, odom, tf, joint_states, camera info, velocity commands) plus a camera image bridge |
| Worlds | SDF 1.7 for Gazebo Classic | Rewritten for Gazebo Sim |
| Velocity message types | — | `twist_mux` set to plain `Twist` (`use_stamped: false`), since Jazzy's `twist_mux` defaults to `TwistStamped`; `twist_stamper` adds the stamp for `diff_drive_controller` |

---

## Control Modes

The `use_ros2_control` launch argument selects how the simulated robot is driven. `robot.urdf.xacro` includes either `ros2_control.xacro` or `gazebo_control.xacro` based on this value.

| Mode | Command | Drive | Odometry, TF and joint states |
|---|---|---|---|
| ros2_control (default) | `use_ros2_control:=true` | `gz_ros2_control` + `diff_drive_controller` (`diff_cont`) | `diff_cont` and `joint_state_broadcaster` (`joint_broad`) |
| Gazebo DiffDrive | `use_ros2_control:=false` | Gazebo `DiffDrive` system | Published by Gazebo, bridged to ROS 2 |

With `ros2_control`, the same controller configuration (`config/my_controllers.yaml`) runs in simulation and on the real robot; only the hardware plugin changes (`GazeboSimSystem` in simulation, `diffdrive_arduino` on hardware).

---

## Velocity Command Flow

All velocity sources go through `twist_mux`, which forwards the highest-priority active input to the robot.

| Input topic | Source | Priority |
|---|---|---|
| `cmd_vel_joy` | Joystick or keyboard teleop | 100 (highest) |
| `cmd_vel_tracker` | Ball tracker | 20 |
| `cmd_vel` | Nav2 | 10 |

```text
teleop / ball tracker / Nav2
        │
    twist_mux ──► /diff_cont/cmd_vel_unstamped  (Twist)
                         │
   ros2_control mode:    ├──► twist_stamper ──► /diff_cont/cmd_vel (TwistStamped) ──► diff_drive_controller
   Gazebo DiffDrive mode:└──► ros_gz_bridge ──► Gazebo cmd_vel ──► DiffDrive system
```

---

## Repository Structure

```text
src/
└── articubot_one/
    ├── description/   # URDF/xacro: chassis, wheels, lidar, camera, depth camera, ros2_control, Gazebo plugins
    ├── config/        # gz_bridge, controllers, twist_mux, joystick, SLAM Toolbox, Nav2, RViz configs
    ├── launch/        # Simulation, robot state publisher, joystick, SLAM, localization, navigation, ball tracker
    └── worlds/        # empty.world, obstacles.world
```

---

## Running

Install dependencies and build:

```bash
cd ~/arti_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

**Simulation** (Gazebo Sim, robot, bridges, joystick, twist_mux and twist_stamper):

```bash
# ros2_control mode (default)
ros2 launch articubot_one launch_sim.launch.py

# Gazebo DiffDrive mode
ros2 launch articubot_one launch_sim.launch.py use_ros2_control:=false

# Load a different world
ros2 launch articubot_one launch_sim.launch.py world:=./src/articubot_one/worlds/obstacles.world
```

**Keyboard teleoperation** (publishes on the highest-priority `twist_mux` input; hold the keys down):

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard --ros-args -r cmd_vel:=cmd_vel_joy
```

**Check the controllers** (ros2_control mode):

```bash
ros2 control list_controllers      # diff_cont and joint_broad should be active
ros2 topic echo /diff_cont/cmd_vel
```

**SLAM mapping** with SLAM Toolbox:

```bash
ros2 launch articubot_one online_async_launch.py use_sim_time:=true
```

**Navigation** with Nav2:

```bash
ros2 launch articubot_one navigation_launch.py use_sim_time:=true
```

Visualise in RViz with the configs in `config/` (for example `main.rviz` or `map.rviz`).

---

## Credits

- Base robot description, controller, SLAM, Nav2 and ball-tracker configuration: [Articulated Robotics `articubot_one`](https://github.com/joshnewans/articubot_one) by Josh Newans (Gazebo Classic).
- Gazebo Sim migration, `ros_gz` bridge setup, switchable control modes and velocity-type fixes: this repository.
