import os

import launch
import launch_ros

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable, RegisterEventHandler
from launch.event_handlers import OnProcessExit
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():

    # 1. 获取功能包路径
    package_path = get_package_share_directory("fishbot_description")
    gazebo_ros_path = get_package_share_directory("gazebo_ros")

    # 2. xacro模型文件路径
    default_model_path = os.path.join(
        package_path, "urdf", "fishbot", "fishbot.urdf.xacro"
    )

    # 3. Gazebo world路径
    default_gazebo_world_path = os.path.join(
        package_path, "world", "custom_room.world"
    )

    # 4. 声明模型参数
    model_arg = DeclareLaunchArgument(
        name="model",
        default_value=default_model_path,
        description="Absolute path to robot URDF/xacro file"
    )
    model_path = LaunchConfiguration("model")

    # 5. 设置Gazebo模型搜索路径
    gazebo_model_path = os.path.join(package_path, '..')
    set_gazebo_model_path_env = SetEnvironmentVariable(
        name="GAZEBO_MODEL_PATH",
        value=[
            os.environ.get("GAZEBO_MODEL_PATH", ""),
            ":",
            gazebo_model_path
        ]
    )

    # 6. robot_state_publisher节点
    robot_state_publisher_node = launch_ros.actions.Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[
            {
                "robot_description": ParameterValue(
                    Command(["xacro ", model_path]),
                    value_type=str
                ),
                "use_sim_time": True,
            }
        ]
    )

    # 7. 启动Gazebo
    action_launch_gazebo = launch.actions.IncludeLaunchDescription(
        launch.launch_description_sources.PythonLaunchDescriptionSource(
            [gazebo_ros_path, "/launch", "/gazebo.launch.py"]
        ),
        launch_arguments={
            "world": default_gazebo_world_path,
            "verbose": "true"
        }.items()
    )

    # 8. 加载机器人模型到Gazebo
    spawn_entity_node = launch_ros.actions.Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        name="spawn_fishbot",
        output="screen",
        arguments=[
            "-topic", "robot_description",
            "-entity", "fishbot"
        ]
    )

    # 9. 加载并激活关节状态广播器 (joint_state_broadcaster)
    load_joint_state_broadcaster = launch_ros.actions.Node(
        package="controller_manager",
        executable="spawner",
        arguments=["fishbot_joint_state_broadcaster"],
        output="screen",
    )

    # 10. 加载并激活差速控制器
    load_diff_drive_controller = launch_ros.actions.Node(
        package="controller_manager",
        executable="spawner",
        arguments=["fishbot_diff_drive_controller"],
        output="screen",
    )

    # 10.1 加载力控制器 (设为 --inactive，防止冲突)
    load_effort_controller = launch_ros.actions.Node(
        package="controller_manager",
        executable="spawner",
        arguments=["fishbot_effort_controller", "--inactive"],
        output="screen",
    )

    # 10.2 话题转发：把最通用的 /cmd_vel 自动转给底层控制器
    relay_cmd_vel_node = launch_ros.actions.Node(
        package="topic_tools",
        executable="relay",
        arguments=["/cmd_vel", "/fishbot_diff_drive_controller/cmd_vel_unstamped"],
        output="screen",
    )

    # 顺序控制：在模型成功加载到 Gazebo 后拉起状态广播器
    load_joint_state_broadcaster_event = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=spawn_entity_node,
            on_exit=[load_joint_state_broadcaster],
        )
    )

    # 顺序控制：广播器加载完成后，拉起差速控制器和力控制器
    load_controllers_event = RegisterEventHandler(
        event_handler=OnProcessExit(
            target_action=load_joint_state_broadcaster,
            on_exit=[load_diff_drive_controller, load_effort_controller],
        )
    )

    # 11. RViz2节点
    default_rviz_config_path = os.path.join(
        package_path, "config", "display_robot_model.rviz"
    )
    rviz_node = launch_ros.actions.Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        arguments=["-d", default_rviz_config_path],
        parameters=[{"use_sim_time": True}]
    )

    # 12. 返回启动描述
    return launch.LaunchDescription(
        [
            set_gazebo_model_path_env,
            model_arg,
            robot_state_publisher_node,
            action_launch_gazebo,
            spawn_entity_node,
            load_joint_state_broadcaster_event,
            load_controllers_event,
            relay_cmd_vel_node,
            rviz_node,
        ]
    )