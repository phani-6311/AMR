# AMR: Autonomous Mobile Robot with SLAM and Nav2 in ROS 2 and Gazebo Sim

A self-paced learning project: a differential-drive mobile robot in **ROS 2 Jazzy** and **Gazebo Sim** (formerly Ignition) that maps an unknown arena with **SLAM Toolbox** and then drives itself to goals and through waypoints with **Nav2**.

The base robot comes from the [Articulated Robotics](https://articulatedrobotics.xyz/) `articubot_one` series (see [Credits](#credits)). On top of it I added switchable control modes, a one-command SLAM setup, a custom obstacle arena, arrow-key teleoperation, a Jazzy-compatible Nav2 configuration, and fixes for issues I found along the way.

<table>
  <tr>
    <td align="center" width="40%">
      <img src="docs/arena_map.png" alt="SLAM map of the obstacle arena" width="100%"><br>
      <sub><b>SLAM map</b> built with SLAM Toolbox</sub>
    </td>
    <td align="center" width="60%">
      <img src="docs/nav2_demo.gif" alt="Nav2 driving autonomously while SLAM maps the arena" width="100%"><br>
      <sub><b>Nav2</b> driving autonomously (RViz + Gazebo Sim)</sub>
    </td>
  </tr>
</table>

---

## Features

- **Gazebo Sim simulation** with a lidar, camera and depth camera, connected to ROS 2 through `ros_gz_bridge`
- **Two control modes**, chosen at launch:
  - `gz_ros2_control` + `diff_drive_controller` (default): the same controllers work on a real robot
  - Gazebo's DiffDrive system (alternative)
- **SLAM mapping** with SLAM Toolbox, started together with the simulation and a preconfigured RViz in one command
- **Autonomous navigation** with Nav2 (MPPI controller): single goals, waypoint following, or navigation through several poses
- **Prioritised velocity control** with `twist_mux`: teleop overrides Nav2
- **Arrow-key teleop node** (`arrow_teleop.py`)
- **Custom 12 m × 10 m obstacle arena** with rooms, doorways, crates, shelves, pillars and barrels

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
| `cmd_vel_joy` | Keyboard / arrow-key teleop or joystick | 100 (highest) |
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

`twist_mux` is set to plain `Twist` (`use_stamped: false`), because on Jazzy it defaults to `TwistStamped`, which clashed with the rest of the chain and stopped teleop from working.

---

## Repository Structure

```text
src/
└── articubot_one/
    ├── description/   # URDF/xacro: chassis, wheels, lidar, camera, depth camera, ros2_control, Gazebo plugins
    ├── config/        # gz_bridge, controllers, twist_mux, SLAM Toolbox, Nav2 (nav2_params_jazzy.yaml), RViz (slam.rviz)
    ├── launch/        # launch_sim, slam_sim (sim + SLAM + RViz), robot state publisher, joystick
    ├── scripts/       # arrow_teleop.py
    ├── maps/          # arena_map.pgm / arena_map.yaml (saved SLAM map)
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

### 1. Simulation only

```bash
# ros2_control mode (default)
ros2 launch articubot_one launch_sim.launch.py world:=./src/articubot_one/worlds/obstacles.world

# Gazebo DiffDrive mode
ros2 launch articubot_one launch_sim.launch.py use_ros2_control:=false
```

Check the controllers (ros2_control mode):

```bash
ros2 control list_controllers      # diff_cont and joint_broad should be active
```

### 2. SLAM mapping (one command)

Starts Gazebo Sim with the obstacle arena, the robot and controllers, SLAM Toolbox, and RViz preconfigured for mapping:

```bash
ros2 launch articubot_one slam_sim.launch.py
```

Drive the robot through every room in a second terminal:

```bash
ros2 run articubot_one arrow_teleop.py
```

| Key | Action |
|---|---|
| ↑ / ↓ | forward / backward |
| ← / → | turn left / right |
| Space | stop |
| + / − | speed up / slow down |
| q | quit |

Save the map when it is complete:

```bash
ros2 run nav2_map_server map_saver_cli -f ~/arti_ws/src/articubot_one/maps/arena_map \
  --ros-args -p use_sim_time:=true -p save_map_timeout:=10.0
```

### 3. Autonomous navigation with Nav2

Keep `slam_sim.launch.py` running and stop the teleop (it has a higher priority than Nav2). In a new terminal:

```bash
ros2 launch nav2_bringup navigation_launch.py use_sim_time:=true \
  params_file:=./src/articubot_one/config/nav2_params_jazzy.yaml
```

When the terminal shows `Managed nodes are active`:

- **Single goal:** click **2D Goal Pose** in RViz and click a free spot on the map.
- **Waypoints:** add the **Navigation 2** panel (Panels → Add New Panel → nav2_rviz_plugins), switch to **Waypoint / Nav Through Poses Mode**, place goals with the **Nav2 Goal** tool, then click **Start Waypoint Following** or **Start Nav Through Poses**.

Useful RViz displays: `/plan` (Path) shows the planned route, `/goal_pose` (Pose) keeps the goal visible, and `/waypoints` (MarkerArray) shows the waypoints.

The Nav2 configuration is Jazzy's default with the MPPI controller, using `/diff_cont/odom` for odometry and a maximum speed of 0.8 m/s.

---

## Credits

This is a self-paced learning project built on the [Articulated Robotics](https://articulatedrobotics.xyz/) `articubot_one` series by Josh Newans.

- **From the tutorial:** robot description, Gazebo Sim plugins and sensors, `ros_gz` bridge configuration, controller configuration, and the base SLAM and Nav2 setup.
- **My work:**
  - switchable control modes (`use_ros2_control` launch argument, conditional controller spawners, and the fix that passes the argument to the robot description)
  - depth-camera migration to Gazebo Sim
  - the `twist_mux` Twist/TwistStamped fix
  - one-command SLAM launch (`slam_sim.launch.py`) with a preconfigured RViz layout (`slam.rviz`)
  - SLAM configuration fixes (mapping mode; removed a hard-coded map path from the original)
  - Nav2 configuration for Jazzy (MPPI controller, odometry topic, speed limits)
  - custom obstacle arena world and the saved SLAM map
  - arrow-key teleop node (`arrow_teleop.py`)
  - package dependency list
