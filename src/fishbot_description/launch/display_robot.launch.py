import os

import launch
import launch_ros

from ament_index_python.packages import get_package_share_directory
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():

    # 1. 获取功能包路径
    package_path = get_package_share_directory("fishbot_description")

    # 2. 默认完全体 Xacro 总文件路径（已修正指向 fishbot.urdf.xacro）
    default_model_path = os.path.join(
        package_path,
        "urdf",
        "fishbot",
        "fishbot.urdf.xacro"
    )

    # 3. 默认 RViz 配置文件
    default_rviz_config_path = os.path.join(
        package_path,
        "config",
        "display_robot_model.rviz"
    )

    # 4. 声明 Launch 参数，方便终端临时换模型
    model_arg = DeclareLaunchArgument(
        name="model",
        default_value=default_model_path,
        description="Absolute path to robot URDF/xacro file"
    )

    # 获取 model 参数值
    model_path = LaunchConfiguration("model")

    # 5. 配置机器人状态发布节点 (Robot State Publisher)
    # 负责把 Xacro 翻译成 URDF 并发布坐标变换（TF）
    robot_state_publisher_node = launch_ros.actions.Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        name="robot_state_publisher",
        output="screen",
        parameters=[{
            "robot_description": ParameterValue(
                Command(["xacro ", model_path]),
                value_type=str
            )
        }]
    )

    # 6. 配置关节状态发布图形界面节点 (Joint State Publisher GUI)
    # 负责弹出一个小控制板，让你能用鼠标拉动滑块控制轮子转动
    joint_state_publisher_gui_node = launch_ros.actions.Node(
        package="joint_state_publisher_gui",
        executable="joint_state_publisher_gui",
        name="joint_state_publisher_gui",
        output="screen"
    )

    # 7. 配置 RViz2 可视化节点
    rviz_node = launch_ros.actions.Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        arguments=[
            "-d",
            default_rviz_config_path
        ]
    )

    # 8. 把所有声明和节点打包返回，交给 ROS 2 并行启动
    return launch.LaunchDescription([
        model_arg,
        robot_state_publisher_node,
        joint_state_publisher_gui_node,
        rviz_node
    ])