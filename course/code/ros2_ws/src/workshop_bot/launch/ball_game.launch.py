"""Start the ball tracker with workshop settings:  ros2 launch workshop_bot ball_game.launch.py"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('mode', default_value='joystick'),
        DeclareLaunchArgument('camera', default_value='0'),
        Node(
            package='workshop_bot',
            executable='ball_tracker',
            name='ball_tracker',
            output='screen',
            parameters=[{
                'mode': LaunchConfiguration('mode'),
                'camera': LaunchConfiguration('camera'),
                'max_linear': 0.25,
                'max_angular': 2.0,
            }],
        ),
    ])
