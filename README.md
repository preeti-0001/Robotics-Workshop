# 🤖 Robotics Projects

A beginner-friendly collection of robotics projects, experiments, and implementations designed for anyone starting their journey in robotics.

This repository contains projects involving computer vision, gesture recognition, robot control, motor interfacing, serial communication, and wireless communication.

Whether you're exploring robotics for the first time or experimenting with hardware and software integration, this repository provides a practical starting point.

## 📘 5-Day Workshop Coursework

**▶ Take the course online: <https://preeti-0001.github.io/Robotics-Workshop/>**

To use it offline, open [`course/index.html`](course/index.html) in a browser. **Robot Quest** is a gamified, multi-page 5-day course (ROS 2, Arduino, ESP32, micro-ROS) for building two robots: **LineBot** (red metal chassis, NodeMCU ESP8266 line follower + gesture remote) and **ROSBot** (clear acrylic chassis, ESP32 with micro-ROS, ultrasonic radar, IMU, encoders, orange-ball vision). It has a quest map, levels with missions, XP and badges, and in-browser games for loading parts and wiring each robot. An optional side quest, **Speaker rescue**, reuses the parts of a broken portable speaker to give ROSBot a voice. Progress is saved in the browser. Sketches and the `workshop_bot` ROS 2 package are in [`course/code/`](course/code/), and photos of the real parts are in [`course/img/`](course/img/). Page content lives in `course/src/`. After editing it or the code, rebuild with `python course/build.py`.

## 📁 Repository Structure

```text
projects/
│
├── ball_control/
│   ├── ball_coordinates.py
│   ├── ball_detection.py
│   ├── ball_robot.py
│   ├── requirements.txt
│   └── test.py
│
├── car_test/
│   ├── 1_car_motor_test.txt
│   ├── 2_pwm_modulation.txt
│   ├── 5_python_serial.txt
│   ├── ball_robot.txt
│   └── serial_test.txt
│
├── gesture_control/
│   ├── camera_test.py
│   ├── main.py
│   ├── requirements.txt
│   └── test_libraries.py
│
├── gesture_test/
│   ├── ball_center.py
│   ├── camera.py
│   ├── color_detect.py
│   ├── doraemon.jpg
│   ├── finger_count.py
│   ├── hand_detect.py
│   ├── hsv.py
│   └── manipulation.py
│
└── transmitter/
    ├── experiment_accelormeter.ino
    ├── receiver_code.ino
    ├── receiver_mac.ino
    └── transmitter_code.ino
```

## 🚀 Projects

### 1. Ball Control

Computer vision-based ball detection and robot control experiments.

**Files:**
- `ball_detection.py` – Detects a ball using computer vision.
- `ball_coordinates.py` – Extracts ball position coordinates.
- `ball_robot.py` – Integrates ball detection with robot control.
- `test.py` – Testing and experimentation.

### 2. Car Test

Experiments with DC motors, PWM modulation, and serial communication.

**Topics covered:**
- DC motor interfacing
- PWM speed control
- Python and microcontroller serial communication
- Motor testing and control

### 3. Gesture Control

Experiments involving camera-based hand gesture recognition and robot control.

**Files:**
- `camera_test.py` – Camera testing.
- `main.py` – Main gesture-control implementation.
- `test_libraries.py` – Library and dependency testing.

### 4. Gesture Test

Individual computer vision and hand-tracking experiments.

**Topics covered:**
- Ball center detection
- Camera interfacing
- Color detection and HSV filtering
- Finger counting
- Hand detection
- Gesture-based manipulation

### 5. Wireless Transmitter and Receiver

Microcontroller-based wireless communication experiments.

**Files:**
- `experiment_accelormeter.ino` – Accelerometer-related experiment.
- `transmitter_code.ino` – Transmitter implementation.
- `receiver_code.ino` – Receiver implementation.
- `receiver_mac.ino` – Receiver implementation using MAC addressing.

## 🛠️ Prerequisites

Before getting started, install the following:

- Python 3.11
- pip (Python package manager)
- Arduino IDE (for `.ino` files)
- Git
- USB drivers for your microcontroller, if required

Hardware requirements depend on the individual project. Common components may include:

- Arduino or ESP-based development boards
- DC motors and motor drivers
- USB camera or webcam
- Sensors and electronic components
- Suitable power supply

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/preeti-0001/robotic_workshop.git
cd robotic_workshop
```

### 2. Create a Python virtual environment

Using Python 3.11:

```powershell
py -3.11 -m venv .venv
```

### 3. Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

For Linux/macOS:

```bash
source .venv/bin/activate
```

### 4. Install project dependencies

Dependencies are maintained separately for projects that require different libraries.

For Ball Control:

```bash
pip install -r projects/ball_control/requirements.txt
```

For Gesture Control:

```bash
pip install -r projects/gesture_control/requirements.txt
```

**Note:** Install dependencies for the project you intend to run. Not every project requires Python packages.

## ▶️ Running the Projects

Run Python scripts from the repository root.

**Ball Control:**

```bash
python projects/ball_control/ball_detection.py
```

**Gesture Control:**

```bash
python projects/gesture_control/main.py
```

**Gesture Experiments:**

```bash
python projects/gesture_test/hand_detect.py
```

**Arduino / ESP Experiments:**

1. Open Arduino IDE.
2. Open the required `.ino` file.
3. Select the appropriate development board.
4. Select the correct COM port.
5. Verify and upload the sketch.

Make sure the required hardware is connected before running hardware-dependent scripts.

## 📚 Learning Areas

This repository provides practical exposure to:

- Robotics fundamentals
- Computer vision with OpenCV
- Hand and gesture recognition
- Object detection and tracking
- DC motor control
- PWM modulation
- Serial communication
- Arduino and ESP development
- Wireless communication
- Hardware-software integration

## 🤝 Contributions

Contributions are welcome!

If you are learning robotics and want to contribute:

1. Fork this repository.
2. Create a new branch.
3. Add your project or improve an existing implementation.
4. Include documentation and hardware requirements.
5. Submit a pull request.

Keep your code readable and document the hardware connections and dependencies wherever possible.

## 🌱 What's Next?

This repository is continuously evolving. More robotics experiments, hardware integrations, computer vision implementations, and autonomous robot projects will be added over time.

**Learn by building. Experiment by breaking things. Improve by understanding why they broke.**

---

⭐ If you find this repository useful, consider giving it a star!