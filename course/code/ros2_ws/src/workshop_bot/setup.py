import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'workshop_bot'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Workshop',
    maintainer_email='workshop@example.com',
    description='ROS 2 nodes for the 5-day robotics workshop',
    license='MIT',
    entry_points={
        'console_scripts': [
            'talker = workshop_bot.talker:main',
            'listener = workshop_bot.listener:main',
            'wanderer = workshop_bot.wanderer:main',
            'ball_tracker = workshop_bot.ball_tracker:main',
            'voice = workshop_bot.voice:main',
        ],
    },
)
