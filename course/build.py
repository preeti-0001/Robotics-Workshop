"""Build the multi-page "Robot Quest" course site from the parts in course/src/.

  python course/build.py

Content lives in course/src/0*.html as <section id="..."> blocks. This script
puts those sections onto separate level pages, adds the game layer (missions,
XP, badges, the loadout and wiring games) and writes:

  course/index.html          home: the two robots, the quest map, your profile
  course/<level>.html        one page per level
  course/assets/quest.css    styles (base styles from src/00_head.html + src/quest.css)
  course/assets/quest.js     copied from src/quest.js

A marker like <!--CODE:03_linebot/03_linebot.ino--> is replaced by that file from
course/code/, HTML-escaped, with Copy and Download buttons.
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / 'src'
LANGS = {'.ino': 'cpp', '.py': 'python', '.xml': 'xml', '.cfg': 'ini'}
SITE = 'Robot Quest'

# --------------------------------------------------------------------------
# Levels
# --------------------------------------------------------------------------
LEVELS = [
    dict(id='B1', file='basecamp-safety.html', track='base', icon='🛡️', title='Safety & electricity',
         sections=['safety'], time='45 min', prereq=[], pos=(70, 270),
         badge=('Safety First', '🛡️'),
         briefing="Before anything gets power, learn the few rules that keep you, your batteries and your boards alive. "
                  "You'll also learn the six ideas of electricity this whole course is built on: voltage, current, resistance, power, ground and logic levels.",
         missions=[('B1-rules', 'Read the Li-ion battery rules out loud to your team', 20),
                   ('B1-gnd', 'Explain to someone why every GND must be connected', 20),
                   ('B1-div', 'Work out the divider output: 5 V × 2 kΩ / (1 kΩ + 2 kΩ) = ?', 30),
                   ('B1-pins', 'On your UNO, point to a GND pin, the 5V pin and one PWM (~) pin', 20)],
         engineer="""<ul>
<li><b>Logic thresholds, exactly.</b> The ATmega328P reads HIGH from 0.6 × V<sub>CC</sub> = 3.0 V at 5 V supply, so a 3.3 V ESP output is a valid HIGH with only 0.3 V of margin. Long wires and noisy motors eat margins, so keep signal wires short.</li>
<li><b>Divider loading.</b> The 1 k/2 k divider has a 667 Ω Thevenin resistance. With the ESP32 input (~5 pF, leakage in nA) the RC time constant is ~3 ns, far below the HC-SR04's microsecond pulses, so timing is unaffected.</li>
<li><b>Battery sag.</b> An 18650 has ~40–80 mΩ internal resistance. Two stalled TT motors (~2 A) drop a 3S pack by 0.3–0.5 V, and that sag is what browns out microcontrollers when the regulator input dips.</li>
</ul>"""),
    dict(id='B2', file='basecamp-arduino.html', track='base', icon='⚡', title='Arduino & power',
         sections=['arduino', 'power'], time='1.5 h', prereq=['B1'], pos=(190, 270),
         badge=('First Spark', '⚡'),
         briefing="Time to make something happen. You'll install the Arduino IDE, upload your first program, light an LED you wired yourself, "
                  "and learn how one battery powers motors <i>and</i> computers at the same time.",
         missions=[('B2-ide', 'Install the Arduino IDE with the ESP32 and ESP8266 board packages', 20),
                   ('B2-blink', 'Upload Blink to the UNO and see the L LED flash', 30),
                   ('B2-led', 'Light an external LED on the breadboard through a 1 kΩ resistor (pin D2)', 30),
                   ('B2-ir', 'Run sketch 01 and watch the IR readings flip over black and white', 40),
                   ('B2-power', 'Draw the power chain from memory: battery → L298N → 5 V → boards', 20)],
         engineer="""<ul>
<li><b>PWM frequencies on the UNO.</b> Pins 5 and 6 run at ~980 Hz (Timer0, which also drives <code>millis()</code>), pins 9/10 at ~490 Hz (Timer1), and 3/11 at ~490 Hz (Timer2). That's why the motor speed pins are 5 and 6: same timer, same frequency for both wheels.</li>
<li><b>Regulator heat.</b> The L298N's 78M05 dissipates (V<sub>in</sub> − 5 V) × I. At 12.6 V and 300 mA that is 2.3 W, which is too hot for its tiny package. Keep the 5 V load small, or add a buck converter for the ESP32 + servo.</li>
<li><b>Non-blocking code.</b> Every sketch here uses <code>millis()</code> scheduling instead of <code>delay()</code>, so a 200 Hz control loop and serial command parsing can share one core. It's a tiny cooperative scheduler.</li>
</ul>"""),
    dict(id='B3', file='parts-codex.html', track='base', icon='📖', title='Parts codex',
         sections=['components'], time='1 h', prereq=['B2'], pos=(310, 270),
         badge=('Collector', '📖'),
         briefing="Every part in your kit has a card here: a photo of <i>your</i> part, a drawing of its pins, how it works and the mistake everyone makes with it. "
                  "Use the filter to see only the parts for the robot you're building.",
         missions=[('B3-match', 'Find every part of your robot in the kit and match it to its photo', 20),
                   ('B3-ohm', 'Measure one resistor with a multimeter (expected: about 1 kΩ)', 20),
                   ('B3-volt', 'Measure both battery packs (full ≈ 12.6 V, empty ≈ 9.6 V)', 30)],
         engineer="""<ul>
<li><b>Open-collector outputs.</b> The HW-201's LM393 comparator can only pull its output LOW; a pull-up resistor on the module makes the HIGH. That's why it works at 3.3 V and 5 V: the HIGH level is whatever VCC you give it.</li>
<li><b>MPU-6050 settings.</b> The code uses ±250 °/s and ±2 g, the most sensitive ranges. The digital low-pass filter (register 0x1A) trades latency for noise. Try DLPF 3 (44 Hz) on a vibrating robot.</li>
<li><b>Ultrasonic physics.</b> The speed of sound is about 331.3 + 0.606·T m/s (T in °C). Between 15 °C and 35 °C a 2 m reading shifts by ~7 cm. Compensate with a temperature reading if you need accuracy.</li>
</ul>"""),
    # ---------------- LineBot track ----------------
    dict(id='L1', file='linebot-loadout.html', track='line', icon='🧩', title='LineBot: load & wire',
         sections=[], game='line', time='1.5 h', prereq=['B3'], pos=(440, 130),
         badge=('LineBot Wired', '🔌'),
         briefing="Your LineBot starts as an empty red metal chassis with two motors. First, <b>load</b> the right parts onto it (watch out: some parts belong to ROSBot!). "
                  "Then play the <b>wiring game</b>: connect every pin correctly on screen, stage by stage. When you win, copy the same wires onto the real robot.",
         missions=[('L1-load', 'Load all LineBot parts onto the chassis (game)', 40, True),
                   ('L1-wire', 'Finish all 5 stages of the wiring game', 60, True),
                   ('L1-mount', 'Mount the real parts on the red chassis, insulated from the metal', 40),
                   ('L1-real', 'Wire the real LineBot exactly like the game, then check it with a friend', 60)],
         engineer="""<ul>
<li><b>Why a power rail?</b> Every return current needs a path back to the battery. Taking all logic grounds to one rail strip (fed by one fat wire from the L298N) keeps motor current out of the sensor ground wires. This is a simple form of star grounding.</li>
<li><b>Wire budget.</b> 32 connections is typical for a small robot, and every one is a possible fault. Professionals use connectors and harnesses for this reason. The game's stage order (power → actuators → logic → sensors) is also the order you should <i>test</i> in.</li>
<li><b>Fault-finding tip.</b> Measure voltages under load. A loose jumper can show 5 V with no current flowing and drop to 3 V when the motors start.</li>
</ul>"""),
    dict(id='L2', file='linebot-build.html', track='line', icon='🏁', title='LineBot: build & code',
         sections=['linebot'], time='3 h', prereq=['L1'], pos=(580, 95),
         badge=('Line Master', '🏁'),
         briefing="Make it move, then make it think. Test the motors with the wheels in the air, mount the three IR eyes, "
                  "and upload the line-follower brain. Then tune it until it flies round the track without leaving the line.",
         missions=[('L2-motor', 'Sketch 02: both wheels go forward, back and spin correctly', 40),
                   ('L2-bar', 'Mount the IR bar in front of the caster, LEDs down, 5–15 mm high', 30),
                   ('L2-tune', 'Tune all 3 IR knobs: OBS LED on over white, off over the tape', 30),
                   ('L2-lap', 'Sketch 03: LineBot completes one full lap on its own', 80),
                   ('L2-pd', 'Tune KP, KD and BASE_SPEED for a faster clean lap, and write down your values', 50)],
         engineer="""<ul>
<li><b>Discrete PD.</b> u[k] = K<sub>P</sub>·e[k] + K<sub>D</sub>·(e[k] − e[k−1]) at a fixed 5 ms step. Because Δt is constant it is folded into K<sub>D</sub>. Change the loop rate and you must rescale K<sub>D</sub>.</li>
<li><b>Quantised error.</b> Three digital sensors give only 7 error levels, so the D term sees steps, not slopes. Try replacing the HW-201s' digital outputs with analog readings (the TCRT5000 type has an analog pin) and a weighted-average position for a much smoother controller.</li>
<li><b>Add I?</b> An integral term removes steady offset on long curves but winds up when the line is lost. If you add it, clamp the integral and reset it in the line-lost state.</li>
</ul>"""),
    dict(id='L3', file='linebot-remote.html', track='line', icon='✋', title='Gesture remote',
         sections=['remote'], game='remote', time='2 h', prereq=['L2'], pos=(720, 130),
         badge=('Jedi Hands', '✋'),
         briefing="Drive LineBot by tilting your hand. A NodeMCU with an IMU in your hand reads the tilt and beams a command letter by radio to the second NodeMCU on the robot. "
                  "Wire the remote in the mini-game first.",
         missions=[('L3-wire', 'Wire the remote in the mini-game', 30, True),
                   ('L3-tx', 'Upload sketch 04 to the remote and see commands in the Serial Monitor', 30),
                   ('L3-rx', 'Upload sketch 05 to LineBot\'s NodeMCU radio', 30),
                   ('L3-drive', 'Drive LineBot round an obstacle by tilting your hand', 60),
                   ('L3-auto', 'Press FLASH to hand over to line-following mode (green LED on)', 40)],
         engineer="""<ul>
<li><b>ESP-NOW</b> sends vendor-specific 802.11 action frames, up to 250 bytes, with no access point and no IP stack, so latency is a few milliseconds. Both ends must be on the same WiFi channel.</li>
<li><b>Tilt from gravity.</b> pitch = atan2(−a<sub>x</sub>, √(a<sub>y</sub>² + a<sub>z</sub>²)). The sketch uses simple thresholds. A complementary filter (98 % gyro + 2 % accel) would reject the hand shaking.</li>
<li><b>Fail-safe design.</b> The robot stops if no command arrives for 500 ms (a watchdog). Ask yourself: which failure modes does that cover, and which does it not (stuck sender, interference, a reset loop)?</li>
</ul>"""),
    # ---------------- ROSBot track ----------------
    dict(id='R1', file='rosbot-loadout.html', track='ros', icon='🧩', title='ROSBot: load & wire',
         sections=[], game='ros', time='1.5 h', prereq=['B3'], pos=(430, 400),
         badge=('ROSBot Wired', '🔌'),
         briefing="ROSBot lives on the clear acrylic chassis that already has encoder discs, a BMS and a switch. <b>Load</b> its parts (careful: some parts belong to LineBot!), "
                  "then win the <b>wiring game</b>, which is bigger than LineBot's, with a radar head, a balance sensor and wheel encoders.",
         missions=[('R1-load', 'Load all ROSBot parts onto the chassis (game)', 40, True),
                   ('R1-wire', 'Finish all 5 stages of the wiring game', 60, True),
                   ('R1-bms', 'Connect all 4 BMS cell wires and check them with a multimeter', 40),
                   ('R1-real', 'Wire the real ROSBot exactly like the game, then check it with a friend', 60)],
         engineer="""<ul>
<li><b>ESP32 pin choice.</b> GPIO 0, 2, 5, 12 and 15 are strapping pins read at boot, and 34–39 are input-only with no pull-ups. That's why the encoders use 34/35 (inputs only, interrupts fine) and nothing hangs on GPIO12, which sets the flash voltage at boot.</li>
<li><b>ADC2 and WiFi.</b> ADC2 pins cannot do analogRead while WiFi is on. None of our sensors are analog, but remember it before you add one.</li>
<li><b>Brown-out detector.</b> If the 5 V rail dips when the servo moves, the ESP32 resets with “Brownout detector was triggered”. Fix the power (a 470 µF capacitor), don't disable the detector.</li>
</ul>"""),
    dict(id='R2', file='rosbot-build.html', track='ros', icon='📡', title='ROSBot: sensors',
         sections=['rosbot'], time='3 h', prereq=['R1'], pos=(530, 450),
         badge=('Sense Maker', '📡'),
         briefing="Give ROSBot its senses one at a time: a scanning ultrasonic radar, an IMU that knows which way it faces, and encoders that count wheel turns. "
                  "Finish with a robot that avoids walls completely on its own.",
         missions=[('R2-radar', 'Sketch 06: watch the radar sweep in the Serial Plotter', 40),
                   ('R2-imu', 'Sketch 07: yaw follows when you turn the robot by hand', 40),
                   ('R2-enc', 'Sketch 08: one wheel turn by hand gives about 20 ticks', 40),
                   ('R2-avoid', 'Sketch 09: ROSBot explores a room without hitting anything', 80)],
         engineer="""<ul>
<li><b>Gyro integration.</b> yaw += (ω<sub>z</sub> − bias)·Δt. A residual bias of 0.05 °/s becomes 3° of drift per minute. That's why the code averages 2 s of samples at startup, and why real robots fuse the gyro with encoders or a magnetometer.</li>
<li><b>Encoder resolution.</b> 20 slots on a 65 mm wheel gives 10.2 mm per tick. Counting both edges doubles that. Single-channel encoders can't sense direction, so the sign comes from the commanded PWM, which is wrong while coasting after a reversal.</li>
<li><b>Ultrasonic pitfalls.</b> Specular reflection off angled walls returns no echo; a 25 ms timeout bounds the loop time.</li>
</ul>"""),
    dict(id='R3', file='ros2-basics.html', track='ros', icon='🐢', title='ROS 2 basics',
         sections=['ros2'], time='3 h', prereq=['B2'], pos=(640, 465),
         badge=('Node Wrangler', '🐢'),
         briefing="ROS 2 is how real robots, from vacuum cleaners to Mars rovers, organise their software: lots of small programs (nodes) that talk by sending messages on named channels (topics). "
                  "You'll drive a turtle, spy on its messages and write your own nodes in Python.",
         missions=[('R3-install', 'Install ROS 2 Jazzy and run ros2 --help', 40),
                   ('R3-turtle', 'Drive turtlesim with the keyboard', 30),
                   ('R3-graph', 'Open rqt_graph and explain every box and arrow', 20),
                   ('R3-nodes', 'Build the workspace and run talker + listener', 50)],
         engineer="""<ul>
<li><b>DDS underneath.</b> ROS 2 nodes discover each other with DDS multicast. Same <code>ROS_DOMAIN_ID</code> = same robot network, so give each team a different ID in a shared classroom.</li>
<li><b>QoS matters.</b> Sensor topics usually use <i>best effort</i> + small depth (drop old data), and commands use <i>reliable</i>. Mismatched QoS between a publisher and a subscriber means silence with no error. Check with <code>ros2 topic info -v</code>.</li>
<li><b>Executors.</b> Callbacks run inside an executor. A slow callback blocks the others on a single-threaded executor. The ball tracker keeps image processing short for that reason.</li>
</ul>"""),
    dict(id='R4', file='rosbot-microros.html', track='ros', icon='🛰️', title='micro-ROS',
         sections=['microros'], time='3 h', prereq=['R2', 'R3'], pos=(750, 445),
         badge=('Connected', '🛰️'),
         briefing="Now ROSBot's ESP32 becomes a real ROS 2 node over WiFi. Your laptop can see its sensors live and drive it from the keyboard. "
                  "This is the moment the two halves of the course click together.",
         missions=[('R4-agent', 'Start the micro-ROS agent in Docker', 30),
                   ('R4-flash', 'Flash sketch 10 with your WiFi name, password and laptop IP', 40),
                   ('R4-node', 'See /rosbot in ros2 node list and echo /distance', 30),
                   ('R4-teleop', 'Drive ROSBot with teleop_twist_keyboard', 60),
                   ('R4-servo', 'Point the radar head with ros2 topic pub /servo_angle', 30)],
         engineer="""<ul>
<li><b>XRCE-DDS.</b> A microcontroller can't run full DDS, so micro-ROS speaks the lightweight DDS-XRCE protocol to the agent, which acts as a proxy into the real DDS graph. All memory is allocated statically at startup, with no heap churn in the loop.</li>
<li><b>Diff-drive kinematics.</b> v<sub>L</sub> = v − ω·L/2, v<sub>R</sub> = v + ω·L/2, with L the wheel separation. Sketch 10 maps those to PWM linearly. Closing the loop on encoder speed (per-wheel PI) is the natural next step.</li>
<li><b>Safety by timeout.</b> No <code>/cmd_vel</code> for 0.5 s → stop. It's the same watchdog pattern as LineBot's remote, now across a network.</li>
</ul>"""),
    dict(id='R5', file='rosbot-vision.html', track='ros', icon='🟠', title='Ball vision',
         sections=['vision'], time='2 h', prereq=['R4'], pos=(845, 395),
         badge=('Ball Hunter', '🟠'),
         briefing="Teach ROSBot to see. A webcam finds the orange ball by its colour, and a ROS 2 node turns “where is the ball?” into “how should I drive?”. "
                  "Hold the ball up and ROSBot follows it.",
         missions=[('R5-hsv', 'Tune the HSV range with the tuner until only the ball is white', 40),
                   ('R5-track', 'Run ball_tracker and drive ROSBot with the ball', 60),
                   ('R5-wander', 'Run the wanderer node: ROS 2 obstacle avoidance', 40)],
         engineer="""<ul>
<li><b>Why HSV.</b> Hue separates colour from brightness, so a shadow changes V but barely changes H. Orange sits around H = 5–25 in OpenCV's 0–179 scale.</li>
<li><b>Pipeline.</b> blur → inRange → morphological open (remove speckles) → largest contour → image moments for the centroid. The horizontal offset from the image centre drives angular velocity: a proportional visual servo.</li>
<li><b>Latency.</b> Camera (~33 ms) + processing + WiFi + micro-ROS adds up to 100–200 ms. A high gain then oscillates, which is exactly the delay-margin problem from control theory.</li>
</ul>"""),
    # ---------------- Finale ----------------
    dict(id='F', file='demo-day.html', track='final', icon='🏆', title='Demo Day',
         sections=['challenges', 'quiz'], time='half day', prereq=['L2', 'R4'], pos=(930, 270),
         badge=('Roboticist', '🏆'),
         briefing="Both robots, four challenges, one quiz. Show what you built, explain how it works and tell the story of one bug you fixed. That's what real engineers do at a design review.",
         missions=[('F-c1', 'Challenge 1: LineBot time trial', 50),
                   ('F-c2', 'Challenge 2: gesture slalom', 50),
                   ('F-c3', 'Challenge 3: ROSBot ball rally', 50),
                   ('F-c4', 'Challenge 4: autonomous explorer', 50),
                   ('F-quiz', 'Answer all 10 quiz questions without peeking', 40)],
         engineer="""<ul>
<li><b>Odometry.</b> Integrate x += d·cos θ, y += d·sin θ from encoder distance d and IMU yaw θ, then publish <code>nav_msgs/Odometry</code> and a TF. RViz will draw ROSBot's path.</li>
<li><b>Next steps.</b> Swap the ultrasonic for a cheap 2D LiDAR and you can run SLAM Toolbox and Nav2, the same stack that runs commercial robots.</li>
</ul>"""),
    # ---------------- Optional side quest ----------------
    dict(id='X1', file='rosbot-speaker.html', track='ros', icon='🔊', title='Speaker rescue',
         sections=['speaker'], time='2 h', prereq=['R4'], pos=(935, 480), optional=True,
         badge=('Second Life', '♻️'),
         briefing="Got a portable speaker with a broken charging port? Don't throw it away. Rescue its working parts, charge its battery safely "
                  "and give ROSBot a voice that beeps faster as it gets closer to a wall. This level is <b>optional</b>: you can finish the course without it.",
         missions=[('X1-check', 'Name every rescued part and measure the cell (3.0–4.2 V is healthy)', 20),
                   ('X1-charge', 'Set up safe charging with a protected TP4056 module (Route A), or store the cell safely (Route B)', 30),
                   ('X1-mount', 'Mount the speaker on ROSBot, away from the IMU, and check it still drives straight', 20),
                   ('X1-voice', 'Route A or B: ROSBot beeps faster as a wall gets closer', 60)],
         engineer="""<ul>
<li><b>Why a bridge output can't touch GND.</b> The MAX98357A drives both speaker terminals in antiphase (a bridge-tied load), which doubles the voltage swing across the coil and gives up to four times the power of a single-ended output. Grounding either terminal shorts half of the bridge.</li>
<li><b>Power budget.</b> A few watts of audio from 5 V means current peaks of several hundred mA, on a rail where the L298N's 78M05 already feeds the ESP32 and servo. <code>VOLUME = 0.15</code> cuts the power to about 2 % of full scale (power goes with amplitude squared). For loud audio, add a separate 5 V buck converter.</li>
<li><b>I²S vs PWM audio.</b> I²S sends 16-bit samples by DMA with its own clocks, so <code>pulseIn()</code> doesn't disturb a playing tone. It also leaves the LEDC channels to the motors and servo.</li>
<li><b>Latency.</b> Bluetooth audio commonly adds 100–300 ms. At 0.2 m/s ROSBot travels 2–6 cm in that time, so the beep informs people while the 15 cm stop stays in the firmware.</li>
</ul>"""),
]

EXTRAS = [
    dict(id='plan', file='plan.html', icon='🗓️', title='5-day plan', sections=['schedule']),
    dict(id='kit', file='kit.html', icon='📦', title='Full kit list', sections=['kit']),
    dict(id='help', file='help.html', icon='🛟', title='Help & glossary', sections=['troubleshooting', 'glossary']),
]

EDGES = [('B1', 'B2'), ('B2', 'B3'), ('B3', 'L1'), ('L1', 'L2'), ('L2', 'L3'), ('L3', 'F'),
         ('B3', 'R1'), ('R1', 'R2'), ('R2', 'R3'), ('R3', 'R4'), ('R4', 'R5'), ('R5', 'F'), ('R4', 'X1')]

TRACKS = {'base': ('Basecamp', 'everyone'), 'line': ('LineBot track', 'Team Line'),
          'ros': ('ROSBot track', 'Team ROS'), 'final': ('Finale', 'everyone')}

RANKS = [(0, 'Rookie'), (150, 'Tinkerer'), (400, 'Builder'), (800, 'Engineer'), (1300, 'Roboticist'), (1800, 'ROS Master')]

# --------------------------------------------------------------------------
# Parts and games
# --------------------------------------------------------------------------
PARTS = {
    'uno': dict(name='Arduino UNO', img='uno', codex='c-uno'),
    'esp32': dict(name='ESP32 DevKit', img='esp32', codex='c-esp32'),
    'node': dict(name='NodeMCU ESP8266', img='nodemcu', codex='c-esp8266'),
    'l298n': dict(name='L298N motor driver', img='l298n', codex='c-l298n'),
    'ir': dict(name='HW-201 IR sensor × 3', img='ir-hw201', codex='c-ir'),
    'hcsr04': dict(name='HC-SR04 ultrasonic', img='hc-sr04', codex='c-ultra'),
    'servo': dict(name='SG90 servo', img='servo-sg90', codex='c-servo'),
    'mpu': dict(name='MPU-6050 IMU', img='mpu6050', codex='c-imu'),
    'b18650': dict(name='3 × 18650 + BMS', img='battery-18650', codex='c-bms'),
    'pack11': dict(name='11.1 V Li-ion pack', img='battery-pack-11v', codex='c-battery'),
    'leds': dict(name='Green + red LED, 2 × 1 kΩ', img='leds', codex='c-proto'),
    'res3': dict(name='3 × 1 kΩ resistors', img='resistors', codex='c-proto'),
    'rail': dict(name='Breadboard rail strip', img='breadboard', codex='c-proto'),
    'ball': dict(name='Orange ball', img='ball', codex='c-misc'),
    'switch': dict(name='Rocker switch', icon='🔘', codex='c-battery'),
    'slot': dict(name='U slot sensor × 2 (buy)', icon='🧲', codex='c-encoder'),
}

LOADOUTS = {
    'line': dict(
        id='lo-line', mission='L1-load', chassis='metal', robot='LineBot',
        slots=[('s-batt', 'Battery (under deck)', 10, 34, 14, 32), ('s-l298n', 'Motor driver', 28, 32, 15, 34),
               ('s-uno', 'Brain', 47, 12, 21, 40), ('s-node', 'Radio', 47, 60, 21, 22),
               ('s-rail', 'Power rail', 70, 12, 9, 46), ('s-leds', 'Status LEDs', 70, 64, 9, 18),
               ('s-ir', 'Eyes × 3', 88, 22, 9, 56)],
        parts=[('uno', 'line', 's-uno', 'Reads the IR eyes and drives the motors. 5 V logic talks straight to the sensors.'),
               ('l298n', 'line', 's-l298n', 'Turns tiny logic signals into the big currents the motors need.'),
               ('ir', 'line', 's-ir', 'Three downward-looking eyes that tell the black line from the white floor.'),
               ('node', 'line', 's-node', 'Receives the gesture remote\'s radio commands and passes them to the UNO.'),
               ('pack11', 'line', 's-batt', 'LineBot\'s energy. The DC plug doubles as its on/off switch.'),
               ('leds', 'line', 's-leds', 'Green = following the line, red = stopped. Instant debugging.'),
               ('rail', 'line', 's-rail', 'One 5 V and one GND strip that every module plugs into.'),
               ('esp32', 'ros', None, 'The ESP32 is ROSBot\'s brain: it runs micro-ROS over WiFi.'),
               ('hcsr04', 'ros', None, 'The ultrasonic radar sits on ROSBot\'s servo head.'),
               ('servo', 'ros', None, 'The servo turns ROSBot\'s radar head, not LineBot.'),
               ('mpu', 'remote', None, 'LineBot\'s IMU goes in your hand: it\'s the gesture remote\'s tilt sensor.'),
               ('b18650', 'ros', None, 'The 18650 holder with the BMS is ROSBot\'s power pack.'),
               ('switch', 'ros', None, 'The switch is already fitted on ROSBot\'s acrylic chassis.'),
               ('ball', 'none', None, 'Nobody carries the ball. It\'s what ROSBot chases with the camera!')]),
    'ros': dict(
        id='lo-ros', mission='R1-load', chassis='acrylic', robot='ROSBot',
        slots=[('s-batt', 'Battery + BMS', 8, 30, 15, 40), ('s-switch', 'Switch', 27, 12, 11, 15),
               ('s-l298n', 'Motor driver', 26, 38, 14, 32), ('s-esp', 'Brain', 43, 28, 19, 40),
               ('s-rail', 'Power rail', 43, 74, 19, 12), ('s-imu', 'Balance sense', 64, 36, 10, 22),
               ('s-div', 'Echo divider', 64, 66, 12, 18), ('s-enc', 'Encoders × 2', 22, 76, 14, 18),
               ('s-servo', 'Head turner', 80, 56, 10, 22), ('s-ultra', 'Radar eyes', 84, 20, 13, 30)],
        parts=[('esp32', 'ros', 's-esp', 'Dual-core with WiFi: powerful enough to be a real ROS 2 node.'),
               ('l298n', 'ros', 's-l298n', 'Same job as on LineBot: logic signals in, motor power out.'),
               ('hcsr04', 'ros', 's-ultra', 'Measures distance with sound echoes, like a bat.'),
               ('servo', 'ros', 's-servo', 'Turns the radar head left and right to scan.'),
               ('mpu', 'ros', 's-imu', 'A gyro that tells ROSBot which way it is facing.'),
               ('b18650', 'ros', 's-batt', '3 cells + BMS protection board = ROSBot\'s safe 11.1 V pack.'),
               ('switch', 'ros', 's-switch', 'One flick and the whole robot is safely off.'),
               ('rail', 'ros', 's-rail', 'The 5 V / GND bus for the servo, sensors and ESP32.'),
               ('res3', 'ros', 's-div', 'Shrinks the 5 V echo pulse to a safe 3.3 V for the ESP32.'),
               ('slot', 'ros', 's-enc', 'U-shaped sensors that count the encoder disc slots. You still need to buy these.'),
               ('uno', 'line', None, 'The UNO is LineBot\'s brain.'),
               ('ir', 'line', None, 'The HW-201s are LineBot\'s eyes. ROSBot\'s encoders need U-shaped slot sensors.'),
               ('node', 'line', None, 'The NodeMCUs are LineBot\'s radio and the gesture remote.'),
               ('pack11', 'line', None, 'The ready-made pack with the DC plug powers LineBot.'),
               ('leds', 'line', None, 'These status LEDs are wired into LineBot\'s code.'),
               ('ball', 'none', None, 'ROSBot chases the ball, but doesn\'t carry it!')]),
}

R, K, O, P, Y, G, B, T, PK = '#dc2626', '#0f172a', '#f97316', '#a855f7', '#eab308', '#16a34a', '#2563eb', '#0891b2', '#db2777'


def comp(cid, name, x, y, w, color, pins, img=None):
    d = dict(id=cid, name=name, x=x, y=y + 40, w=w, color=color,
             pins=[dict(id=p[0], label=p[1], side=p[2]) for p in pins])
    if img:
        d['img'] = 'img/' + img + '.jpg'
    return d


def drv_pins():
    return [('v12', '12V', 'top'), ('gnd', 'GND', 'top'), ('v5', '5V', 'top'),
            ('o1', 'OUT1', 'left'), ('o2', 'OUT2', 'left'), ('o3', 'OUT3', 'right'), ('o4', 'OUT4', 'right'),
            ('ena', 'ENA', 'bottom'), ('in1', 'IN1', 'bottom'), ('in2', 'IN2', 'bottom'),
            ('in3', 'IN3', 'bottom'), ('in4', 'IN4', 'bottom'), ('enb', 'ENB', 'bottom')]


WIRING = {
    'line': dict(
        id='wg-line', mission='L1-wire', robot='LineBot', w=1000, h=750,
        comps=[comp('bat', '11.1 V pack (DC lead)', 20, 20, 170, '#0d9488', [('p', '+ red', 'right'), ('n', '− black', 'right')], 'battery-pack-11v'),
               comp('drv', 'L298N driver', 330, 30, 320, '#dc2626', drv_pins(), 'l298n'),
               comp('ml', 'Left motor', 30, 210, 150, '#ca8a04', [('a', 'wire A', 'right'), ('b', 'wire B', 'right')]),
               comp('mr', 'Right motor', 820, 210, 150, '#ca8a04', [('a', 'wire A', 'left'), ('b', 'wire B', 'left')]),
               comp('uno', 'Arduino UNO', 290, 400, 430, '#1d4ed8',
                    [('d2', 'D2', 'top'), ('d4', 'D4', 'top'), ('d5', 'D5~', 'top'), ('d6', 'D6~', 'top'), ('d7', 'D7', 'top'),
                     ('d8', 'D8', 'top'), ('d9', 'D9~', 'top'), ('d10', 'D10~', 'top'), ('d12', 'D12', 'top'),
                     ('a0', 'A0', 'left'), ('a1', 'A1', 'left'), ('a2', 'A2', 'left'),
                     ('v5', '5V', 'bottom'), ('gnd', 'GND', 'bottom')], 'uno'),
               comp('irl', 'IR left', 20, 340, 150, '#2563eb', [('out', 'OUT', 'right'), ('gnd', 'GND', 'right'), ('vcc', 'VCC', 'right')], 'ir-hw201'),
               comp('irc', 'IR centre', 20, 460, 150, '#2563eb', [('out', 'OUT', 'right'), ('gnd', 'GND', 'right'), ('vcc', 'VCC', 'right')], 'ir-hw201'),
               comp('irr', 'IR right', 20, 580, 150, '#2563eb', [('out', 'OUT', 'right'), ('gnd', 'GND', 'right'), ('vcc', 'VCC', 'right')], 'ir-hw201'),
               comp('rail', 'Power rail strip', 330, 640, 360, '#64748b', [('p', '+5V rail', 'top'), ('n', 'GND rail', 'top')], 'breadboard'),
               comp('node', 'NodeMCU (radio)', 810, 360, 170, '#0f172a', [('d4', 'D4', 'left'), ('vin', 'VIN', 'left'), ('gnd', 'GND', 'left')], 'nodemcu'),
               comp('ledg', 'Green LED + 1 kΩ', 810, 500, 170, '#16a34a', [('p', '+ via 1 kΩ', 'left'), ('n', '− short leg', 'left')], 'leds'),
               comp('ledr', 'Red LED + 1 kΩ', 810, 610, 170, '#dc2626', [('p', '+ via 1 kΩ', 'left'), ('n', '− short leg', 'left')], 'leds')],
        stages=[
            dict(name='Power up', icon='⚡', wires=[
                ('bat.p', 'drv.v12', R, 'Battery + into the driver\'s motor supply'),
                ('bat.n', 'drv.gnd', K, 'Battery − to the driver ground'),
                ('drv.v5', 'rail.p', O, 'The driver\'s 5 V regulator feeds the + rail'),
                ('drv.gnd', 'rail.n', K, 'Driver ground to the GND rail')]),
            dict(name='Muscles', icon='💪', wires=[
                ('drv.o1', 'ml.a', P, 'Left motor, first lead'), ('drv.o2', 'ml.b', P, 'Left motor, second lead'),
                ('drv.o3', 'mr.a', P, 'Right motor, first lead'), ('drv.o4', 'mr.b', P, 'Right motor, second lead')]),
            dict(name='Brain link', icon='🧠', wires=[
                ('uno.v5', 'rail.p', O, 'Power the UNO from the 5 V rail'), ('uno.gnd', 'rail.n', K, 'UNO ground to the GND rail'),
                ('drv.ena', 'uno.d5', Y, 'Left motor speed (needs a PWM pin)'), ('drv.in1', 'uno.d7', G, 'Left motor direction A'),
                ('drv.in2', 'uno.d8', G, 'Left motor direction B'), ('drv.in3', 'uno.d9', T, 'Right motor direction A'),
                ('drv.in4', 'uno.d10', T, 'Right motor direction B'), ('drv.enb', 'uno.d6', Y, 'Right motor speed (needs a PWM pin)')]),
            dict(name='Eyes', icon='👀', wires=[
                ('irl.vcc', 'rail.p', O, 'Left eye power'), ('irl.gnd', 'rail.n', K, 'Left eye ground'), ('irl.out', 'uno.a0', PK, 'Left eye signal'),
                ('irc.vcc', 'rail.p', O, 'Centre eye power'), ('irc.gnd', 'rail.n', K, 'Centre eye ground'), ('irc.out', 'uno.a1', P, 'Centre eye signal'),
                ('irr.vcc', 'rail.p', O, 'Right eye power'), ('irr.gnd', 'rail.n', K, 'Right eye ground'), ('irr.out', 'uno.a2', T, 'Right eye signal')]),
            dict(name='Radio & lights', icon='📡', wires=[
                ('node.vin', 'rail.p', O, 'Radio power (5 V into VIN)'), ('node.gnd', 'rail.n', K, 'Radio ground'),
                ('node.d4', 'uno.d12', '#f43f5e', 'One-way serial: radio TX to the UNO\'s software-serial RX'),
                ('ledg.p', 'uno.d2', G, 'Green status LED: line-following mode'), ('ledg.n', 'rail.n', K, 'Green LED to ground'),
                ('ledr.p', 'uno.d4', R, 'Red status LED: stopped'), ('ledr.n', 'rail.n', K, 'Red LED to ground')])]),
    'ros': dict(
        id='wg-ros', mission='R1-wire', robot='ROSBot', w=1000, h=830,
        comps=[comp('bat', '18650 pack + BMS', 20, 20, 160, '#0d9488', [('p', 'P+ / B+', 'right'), ('n', 'P−', 'right')], 'battery-18650'),
               comp('sw', 'Switch', 215, 20, 110, '#1f2937', [('i', 'IN', 'left'), ('o', 'OUT', 'right')]),
               comp('drv', 'L298N driver', 380, 40, 320, '#dc2626', drv_pins(), 'l298n'),
               comp('ml', 'Left motor', 30, 220, 150, '#ca8a04', [('a', 'wire A', 'right'), ('b', 'wire B', 'right')]),
               comp('mr', 'Right motor', 830, 220, 150, '#ca8a04', [('a', 'wire A', 'left'), ('b', 'wire B', 'left')]),
               comp('esp', 'ESP32 DevKit', 290, 430, 430, '#111827',
                    [('g25', 'G25', 'top'), ('g26', 'G26', 'top'), ('g27', 'G27', 'top'), ('g33', 'G33', 'top'), ('g14', 'G14', 'top'), ('g13', 'G13', 'top'),
                     ('g23', 'G23', 'left'), ('g18', 'G18', 'left'), ('g19', 'G19', 'left'),
                     ('g21', 'G21', 'right'), ('g22', 'G22', 'right'), ('g34', 'G34', 'right'), ('g35', 'G35', 'right'),
                     ('v5', 'V5', 'bottom'), ('gnd', 'GND', 'bottom'), ('v33', '3V3', 'bottom')], 'esp32'),
               comp('us', 'HC-SR04', 20, 360, 160, '#1e40af', [('vcc', 'VCC', 'right'), ('trig', 'Trig', 'right'), ('echo', 'Echo', 'right'), ('gnd', 'Gnd', 'right')], 'hc-sr04'),
               comp('div', 'Divider 1 k / 2 k', 20, 530, 160, '#64748b', [('in', 'IN (5 V)', 'right'), ('out', 'OUT (3.3 V)', 'right'), ('gnd', 'GND', 'right')], 'resistors'),
               comp('srv', 'SG90 servo', 20, 660, 160, '#2563eb', [('v5', 'red 5V', 'right'), ('sig', 'orange SIG', 'right'), ('gnd', 'brown GND', 'right')], 'servo-sg90'),
               comp('imu', 'MPU-6050', 820, 380, 160, '#4338ca', [('vcc', 'VCC', 'left'), ('gnd', 'GND', 'left'), ('scl', 'SCL', 'left'), ('sda', 'SDA', 'left')], 'mpu6050'),
               comp('encl', 'Encoder L', 820, 545, 160, '#0f766e', [('vcc', 'VCC', 'left'), ('gnd', 'GND', 'left'), ('out', 'D0', 'left')]),
               comp('encr', 'Encoder R', 820, 670, 160, '#0f766e', [('vcc', 'VCC', 'left'), ('gnd', 'GND', 'left'), ('out', 'D0', 'left')]),
               comp('rail', 'Power rail strip', 330, 720, 360, '#64748b', [('p', '+5V rail', 'top'), ('n', 'GND rail', 'top')], 'breadboard')],
        stages=[
            dict(name='Power up', icon='⚡', wires=[
                ('bat.p', 'sw.i', R, 'Battery + into the switch'), ('sw.o', 'drv.v12', R, 'Switched + into the driver\'s motor supply'),
                ('bat.n', 'drv.gnd', K, 'Battery − (BMS P−) to the driver ground'),
                ('drv.v5', 'rail.p', O, 'The driver\'s 5 V regulator feeds the + rail'), ('drv.gnd', 'rail.n', K, 'Driver ground to the GND rail'),
                ('esp.v5', 'rail.p', O, 'Power the ESP32 through V5 (VIN)'), ('esp.gnd', 'rail.n', K, 'ESP32 ground')]),
            dict(name='Muscles', icon='💪', wires=[
                ('drv.o1', 'ml.a', P, 'Left motor, first lead'), ('drv.o2', 'ml.b', P, 'Left motor, second lead'),
                ('drv.o3', 'mr.a', P, 'Right motor, first lead'), ('drv.o4', 'mr.b', P, 'Right motor, second lead')]),
            dict(name='Brain link', icon='🧠', wires=[
                ('drv.ena', 'esp.g25', Y, 'Left motor speed (LEDC channel 0)'), ('drv.in1', 'esp.g26', G, 'Left motor direction A'),
                ('drv.in2', 'esp.g27', G, 'Left motor direction B'), ('drv.enb', 'esp.g33', Y, 'Right motor speed (LEDC channel 1)'),
                ('drv.in3', 'esp.g14', T, 'Right motor direction A'), ('drv.in4', 'esp.g13', T, 'Right motor direction B')]),
            dict(name='Radar head', icon='📡', wires=[
                ('us.vcc', 'rail.p', O, 'Ultrasonic needs 5 V'), ('us.gnd', 'rail.n', K, 'Ultrasonic ground'),
                ('us.trig', 'esp.g23', G, 'Trigger pulse out (3.3 V is enough)'), ('us.echo', 'div.in', PK, 'The 5 V echo goes into the divider first…'),
                ('div.out', 'esp.g18', PK, '…and comes out at a safe 3.3 V'), ('div.gnd', 'rail.n', K, 'Divider bottom to ground'),
                ('srv.v5', 'rail.p', O, 'Servo power from the 5 V rail'), ('srv.gnd', 'rail.n', K, 'Servo ground'),
                ('srv.sig', 'esp.g19', '#ea580c', 'Servo angle pulse (50 Hz PWM)')]),
            dict(name='Balance & odometry', icon='🧭', wires=[
                ('imu.vcc', 'esp.v33', '#7c3aed', 'IMU runs on 3.3 V'), ('imu.gnd', 'rail.n', K, 'IMU ground'),
                ('imu.sda', 'esp.g21', B, 'I²C data'), ('imu.scl', 'esp.g22', T, 'I²C clock'),
                ('encl.vcc', 'esp.v33', '#7c3aed', 'Left encoder on 3.3 V (safe output for the ESP32)'), ('encl.gnd', 'rail.n', K, 'Left encoder ground'),
                ('encl.out', 'esp.g34', G, 'Left encoder pulses (input-only pin)'),
                ('encr.vcc', 'esp.v33', '#7c3aed', 'Right encoder on 3.3 V'), ('encr.gnd', 'rail.n', K, 'Right encoder ground'),
                ('encr.out', 'esp.g35', G, 'Right encoder pulses (input-only pin)')])]),
    'remote': dict(
        id='wg-remote', mission='L3-wire', robot='Gesture remote', w=1000, h=300,
        comps=[comp('node', 'NodeMCU (remote)', 160, 60, 220, '#0f172a', [('v33', '3V3', 'right'), ('gnd', 'GND', 'right'), ('d1', 'D1', 'right'), ('d2', 'D2', 'right')], 'nodemcu'),
               comp('imu', 'MPU-6050', 620, 60, 200, '#4338ca', [('vcc', 'VCC', 'left'), ('gnd', 'GND', 'left'), ('scl', 'SCL', 'left'), ('sda', 'SDA', 'left')], 'mpu6050')],
        stages=[dict(name='Hand controller', icon='✋', wires=[
            ('node.v33', 'imu.vcc', '#7c3aed', 'IMU power from 3.3 V'), ('node.gnd', 'imu.gnd', K, 'Common ground'),
            ('node.d2', 'imu.sda', B, 'I²C data (the code says Wire.begin(D2, D1))'), ('node.d1', 'imu.scl', T, 'I²C clock')])]),
}

INVENTORY_JOBS = {'line': 'LineBot', 'ros': 'ROSBot'}

# Which component cards belong to which robot (codex filter)
CODEX_TAGS = {'c-uno': 'line', 'c-esp32': 'ros', 'c-esp8266': 'line remote', 'c-l298n': 'line ros', 'c-motor': 'line ros',
              'c-battery': 'line ros', 'c-bms': 'ros', 'c-ir': 'line', 'c-encoder': 'ros', 'c-servo': 'ros', 'c-ultra': 'ros',
              'c-imu': 'ros remote', 'c-proto': 'line ros', 'c-misc': 'line ros'}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def code_block(match):
    rel = match.group(1)
    path = ROOT / 'code' / rel
    text = path.read_text(encoding='utf-8').rstrip('\n')
    lang = LANGS.get(path.suffix, 'text')
    return (
        f'<div class="codeblock" data-lang="{lang}">'
        f'<div class="codehead"><span class="fname">code/{rel}</span>'
        f'<span class="codeacts"><a href="code/{rel}" download>Download</a>'
        f'<button type="button" class="copy">Copy</button></span></div>'
        f'<pre><code>{html.escape(text, quote=False)}</code></pre></div>'
    )


def jdump(obj):
    return json.dumps(obj, ensure_ascii=False).replace('</', '<\\/')


def load_sections():
    text = ''.join(p.read_text(encoding='utf-8') for p in sorted(SRC.glob('0*.html')))
    css = re.search(r'<style>(.*?)</style>', text, re.S).group(1)
    secs = {m.group(1): m.group(2) for m in re.finditer(r'<section id="([^"]+)">(.*?)</section>', text, re.S)}
    for k, v in secs.items():
        v = re.sub(r'<span class="num">\d+</span>', '', v)
        v = v.replace('path/to/IIT_Robotics_Workshop/course', 'path/to/course')
        secs[k] = v
    return css, secs


def tag_codex(body):
    def add(m):
        cid = m.group(1)
        return f'<article class="comp" id="{cid}" data-robots="{CODEX_TAGS.get(cid, "line ros")}">'
    return re.sub(r'<article class="comp" id="([^"]+)">', add, body)


def topbar(active):
    links = [('index.html', '🗺️ Map', 'home'), ('linebot-loadout.html', '🟧 LineBot', 'line'),
             ('rosbot-loadout.html', '🟦 ROSBot', 'ros'), ('parts-codex.html', '📖 Parts', 'parts'),
             ('plan.html', '🗓️ Plan', 'plan'), ('help.html', '🛟 Help', 'help')]
    items = ''.join(f'<a href="{h}" class="{"on" if k == active else ""}">{t}</a>' for h, t, k in links)
    return f'''<header class="topbar">
  <a class="brand" href="index.html"><span class="logo">🤖</span><span>{SITE}<small>Build two robots in five days</small></span></a>
  <nav class="toplinks">{items}</nav>
  <a class="player" href="index.html#profile" title="Your rank and XP">
    <span class="rank" data-rank>Rookie</span>
    <span class="xpbar"><i data-xpfill></i></span>
    <span class="xp"><b data-xp>0</b> XP</span>
  </a>
</header>'''


def page_shell(title, body, page_id, track, active, extra_head=''):
    data = dict(levels=[dict(id=l['id'], file=l['file'], title=l['title'], icon=l['icon'], track=l['track'],
                             prereq=l['prereq'], badge=l['badge'], optional=l.get('optional', False),
                             missions=[dict(id=m[0], xp=m[2]) for m in l['missions']]) for l in LEVELS],
                ranks=RANKS)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · {SITE}</title>
<link rel="stylesheet" href="assets/quest.css">{extra_head}
</head>
<body data-page="{page_id}" data-track="{track}">
{topbar(active)}
<main class="page">
{body}
</main>
<footer class="sitefoot">{SITE} · a 5-day robotics workshop · ROS 2 · Arduino · ESP32 · progress is saved in this browser only</footer>
<script type="application/json" id="quest-data">{jdump(data)}</script>
<script src="assets/quest.js"></script>
</body>
</html>
'''


def missions_html(level):
    items = []
    for m in level['missions']:
        mid, text, xp = m[0], m[1], m[2]
        auto = len(m) > 3 and m[3]
        dis = ' disabled' if auto else ''
        tag = '<span class="auto">auto: complete the game</span>' if auto else ''
        items.append(f'<li><label><input type="checkbox" class="mission" data-mid="{mid}" data-xp="{xp}"{dis}>'
                     f'<span class="mtext">{text}{tag}</span><span class="mxp">+{xp} XP</span></label></li>')
    total = sum(m[2] for m in level['missions'])
    return (f'<div class="missions" data-level="{level["id"]}"><div class="mhead"><h2>Missions</h2>'
            f'<span class="mprog"><b data-mdone>0</b>/{len(level["missions"])} · {total} XP</span></div>'
            f'<ul>{"".join(items)}</ul></div>')


def inventory_html(robot):
    lo = LOADOUTS[robot]
    rows = ''.join(
        f'<li><a href="parts-codex.html#{PARTS[p]["codex"]}">'
        + (f'<img src="img/{PARTS[p]["img"]}.jpg" alt="" loading="lazy">' if 'img' in PARTS[p] else f'<span class="ico">{PARTS[p]["icon"]}</span>')
        + f'<b>{PARTS[p]["name"]}</b><small>{why}</small></a></li>'
        for p, owner, slot, why in lo['parts'] if owner == robot)
    chassis = 'red metal chassis + 2 TT motors (already on it)' if robot == 'line' else 'clear acrylic chassis + 2 TT motors + encoder discs (already on it)'
    return (f'<details class="inventory"><summary><b>{lo["robot"]} parts list</b> <small>(spoiler for the loadout game, open it after you win)</small></summary>'
            f'<p class="kicker">Starts from the <b>{chassis}</b>. Tap a part to open its codex card.</p><ul>{rows}</ul></details>')


def game_html(kind):
    out = []
    if kind in LOADOUTS:
        lo = LOADOUTS[kind]
        data = dict(id=lo['id'], mission=lo['mission'], chassis=lo['chassis'], robot=lo['robot'],
                    slots=[dict(id=s[0], label=s[1], x=s[2], y=s[3], w=s[4], h=s[5]) for s in lo['slots']],
                    parts=[dict(key=p, name=PARTS[p]['name'], img=('img/' + PARTS[p]['img'] + '.jpg') if 'img' in PARTS[p] else None,
                                icon=PARTS[p].get('icon'), owner=o, slot=s, why=w) for p, o, s, w in lo['parts']])
        out.append(f'''<section class="game" id="loadout">
<h2>Stage 1 · Load the parts</h2>
<p class="kicker">Tap a part in the bin. If it belongs on {lo["robot"]} it flies to its place on the chassis. If not, you'll find out whose it is. Load every part to unlock the wiring game.</p>
<div class="loadout" data-game="loadout"><script type="application/json">{jdump(data)}</script></div>
</section>''')
        out.append(inventory_html(kind))
    wg = WIRING['line' if kind == 'line' else 'ros' if kind == 'ros' else 'remote']
    data = dict(id=wg['id'], mission=wg['mission'], robot=wg['robot'], w=wg['w'], h=wg['h'] + 40, comps=wg['comps'],
                stages=[dict(name=s['name'], icon=s['icon'],
                             wires=[dict(a=a, b=b, color=c, desc=d) for a, b, c, d in s['wires']]) for s in wg['stages']])
    n = sum(len(s['wires']) for s in wg['stages'])
    title = 'Stage 2 · The wiring game' if kind in LOADOUTS else 'Mini-game · Wire the remote'
    out.append(f'''<section class="game" id="wiring">
<h2>{title}</h2>
<p class="kicker">Tap a pin, then tap the pin it connects to. A correct wire snaps into place; a wrong one sparks. {n} wires{f" in {len(wg['stages'])} stages" if len(wg['stages']) > 1 else ""}.
<b>Guided</b> mode names both pins; <b>Engineer</b> mode only tells you what the wire is for. Beat your best time!</p>
<div class="wiregame" data-game="wiring"><script type="application/json">{jdump(data)}</script></div>
</section>''')
    if kind == 'line':
        out.append('<div class="callout tip"><p><b>No breadboard for the power rail?</b> Play the game as it is, then wire the real robot with the '
                   '<a href="linebot-build.html#linebot-wires">wire-by-wire steps</a>. They need no breadboard and no solder.</p></div>')
    return '\n'.join(out)


def fix_links(body, here, idmap):
    def sub(m):
        anchor = m.group(1)
        target = idmap.get(anchor)
        if target and target != here:
            return f'href="{target}#{anchor}"'
        return m.group(0)
    body = re.sub(r'href="#([^"]+)"', sub, body)

    def sect(m):  # "<a href="x.html#id">§7</a>" -> level title
        href = m.group(1)
        f = href.split('#')[0] or here
        name = next((l['title'] for l in LEVELS if l['file'] == f), None) or next((e['title'] for e in EXTRAS if e['file'] == f), 'open')
        return f'<a href="{href}">{name}</a>'
    return re.sub(r'<a href="([^"]+)">§\d+</a>', sect, body)


def level_page(level, secs, idmap):
    i = LEVELS.index(level)
    tname = TRACKS[level['track']][0]
    lvl_in_track = [l for l in LEVELS if l['track'] == level['track']].index(level) + 1
    chip = 'Optional side quest' if level.get('optional') else f'{tname} · Level {lvl_in_track}'
    total = sum(m[2] for m in level['missions'])
    hero = f'''<div class="levelhero t-{level['track']}">
  <div class="lh-left">
    <span class="lh-chip">{chip}</span>
    <h1><span class="lh-icon">{level['icon']}</span>{level['title']}</h1>
    <div class="lh-meta"><span>⏱ {level['time']}</span><span>⭐ {total} XP</span><span>🏅 Badge: {level['badge'][1]} {level['badge'][0]}</span></div>
  </div>
  <button type="button" class="startbtn" data-start>▶ Start mission</button>
</div>
<div class="briefing"><div class="br-tag">Mission briefing</div><p>{level['briefing']}</p></div>
{missions_html(level)}
<nav class="onpage" aria-label="On this page"></nav>'''
    body_parts = [hero]
    if level.get('game'):
        body_parts.append(game_html(level['game']))
    if level['track'] in ('line', 'ros') and level['id'] not in ('L1', 'R1', 'R3', 'X1'):
        robot = level['track']
        chips = ''.join(f'<a href="parts-codex.html#{PARTS[p]["codex"]}" class="pchip">'
                        + (f'<img src="img/{PARTS[p]["img"]}.jpg" alt="">' if 'img' in PARTS[p] else PARTS[p]['icon'])
                        + f'{PARTS[p]["name"]}</a>' for p, o, s, w in LOADOUTS[robot]['parts'] if o == robot)
        body_parts.append(f'<div class="partstrip"><b>{LOADOUTS[robot]["robot"]} parts:</b> {chips}</div>')
    for s in level['sections']:
        body = secs[s]
        if s == 'components':
            body = tag_codex(body)
            body = body.replace('<h2>Component guide</h2>', '<h2>Component guide</h2>\n<div class="filter" role="group" aria-label="Show parts for">'
                                '<button type="button" class="on" data-filter="all">All parts</button>'
                                '<button type="button" data-filter="line">🟧 LineBot</button>'
                                '<button type="button" data-filter="ros">🟦 ROSBot</button>'
                                '<button type="button" data-filter="remote">✋ Remote</button></div>', 1)
        body_parts.append(f'<section id="{s}">{body}</section>')
    body_parts.append(f'<details class="engineer"><summary><span>🎓 Engineer\'s corner</span><small>for advanced builders: the deeper why</small></summary>{level["engineer"]}</details>')
    nxt = [l for l in LEVELS if level['id'] in l['prereq']]
    prev = next((l for l in LEVELS if l['id'] == level['prereq'][-1]), None) if level['prereq'] else None
    nav = '<nav class="levelnav">'
    nav += f'<a class="prev" href="{prev["file"]}">← {prev["icon"]} {prev["title"]}</a>' if prev else '<a class="prev" href="index.html">← Map</a>'
    nav += '<div class="nexts">' + ''.join(f'<a class="next t-{n["track"]}" href="{n["file"]}">{"Optional" if n.get("optional") else "Next"}: {n["icon"]} {n["title"]} →</a>' for n in nxt) + \
           ('' if nxt else '<a class="next" href="index.html">Back to the map 🗺️</a>') + '</div></nav>'
    body_parts.append(nav)
    body = '\n'.join(body_parts)
    body = fix_links(body, level['file'], idmap)
    active = {'line': 'line', 'ros': 'ros'}.get(level['track'], 'parts' if level['id'] == 'B3' else 'home')
    return page_shell(level['title'], body, level['id'], level['track'], active)


def extra_page(ex, secs, idmap):
    body = f'<div class="levelhero t-extra"><div class="lh-left"><span class="lh-chip">Reference</span><h1><span class="lh-icon">{ex["icon"]}</span>{ex["title"]}</h1></div></div>\n<nav class="onpage" aria-label="On this page"></nav>\n'
    body += '\n'.join(f'<section id="{s}">{secs[s]}</section>' for s in ex['sections'])
    body = fix_links(body, ex['file'], idmap)
    return page_shell(ex['title'], body, ex['id'], 'extra', ex['id'])


def quest_map():
    pos = {l['id']: l['pos'] for l in LEVELS}
    paths = []
    for a, b in EDGES:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        dx = (x2 - x1) / 2
        paths.append(f'<path class="edge" data-to="{b}" d="M{x1} {y1} C{x1 + dx} {y1} {x2 - dx} {y2} {x2} {y2}"/>')
    nodes = ''.join(
        f'<a class="node t-{l["track"]}{" optional" if l.get("optional") else ""}" data-level="{l["id"]}" href="{l["file"]}" style="left:{l["pos"][0] / 10}%;top:{l["pos"][1] / 5.4}%">'
        f'<span class="disc">{l["icon"]}</span><span class="lbl">{l["title"]}</span><span class="st"></span></a>' for l in LEVELS)
    return f'''<div class="qmap-wrap"><div class="qmap">
<svg viewBox="0 0 1000 540" preserveAspectRatio="none" aria-hidden="true">
  <text x="190" y="215" class="tlabel base">BASECAMP</text>
  <text x="580" y="40" class="tlabel line">LINEBOT TRACK · red metal chassis</text>
  <text x="640" y="525" class="tlabel ros">ROSBOT TRACK · clear acrylic chassis</text>
  <text x="930" y="215" class="tlabel final">FINALE</text>
  {''.join(paths)}
</svg>
{nodes}
</div></div>'''


def home_page(idmap):
    intro = (SRC / 'home.html').read_text(encoding='utf-8')
    intro = intro.replace('<!--QUESTMAP-->', quest_map())
    log = ''.join(f'<li data-level="{l["id"]}"><a href="{l["file"]}"><span class="li-ico">{l["icon"]}</span>'
                  f'<span class="li-t"><b>{l["title"]}</b><small>{"Optional side quest" if l.get("optional") else TRACKS[l["track"]][0]} · {sum(m[2] for m in l["missions"])} XP · {l["time"]}</small></span>'
                  f'<span class="li-st"></span></a></li>' for l in LEVELS)
    intro = intro.replace('<!--QUESTLOG-->', f'<ol class="questlog">{log}</ol>')
    badges = ''.join(f'<div class="badge" data-badge="{l["id"]}"><span class="medal">{l["badge"][1]}</span><b>{l["badge"][0]}</b><small>{l["title"]}</small></div>' for l in LEVELS)
    intro = intro.replace('<!--BADGES-->', badges)
    ranks = ''.join(f'<li><b>{n}</b> {x} XP</li>' for x, n in RANKS)
    intro = intro.replace('<!--RANKS-->', ranks)
    return page_shell('Build two robots in five days', fix_links(intro, 'index.html', idmap), 'home', 'home', 'home')


def main():
    css, secs = load_sections()
    (ROOT / 'assets').mkdir(exist_ok=True)
    (ROOT / 'assets' / 'quest.css').write_text(css.strip() + '\n\n' + (SRC / 'quest.css').read_text(encoding='utf-8'), encoding='utf-8')
    (ROOT / 'assets' / 'quest.js').write_text((SRC / 'quest.js').read_text(encoding='utf-8'), encoding='utf-8')

    # which page holds which id
    idmap = {}
    for page in LEVELS + EXTRAS:
        for s in page['sections']:
            idmap[s] = page['file']
            for i in re.findall(r'id="([^"]+)"', secs[s]):
                idmap.setdefault(i, page['file'])
    idmap.update({'loadout': None, 'wiring': None})
    used = {s for p in LEVELS + EXTRAS for s in p['sections']}
    missing = set(secs) - used
    if missing:
        raise SystemExit(f'sections not placed on any page: {missing}')

    n_code = 0
    out = {'index.html': home_page(idmap)}
    for l in LEVELS:
        out[l['file']] = level_page(l, secs, idmap)
    for e in EXTRAS:
        out[e['file']] = extra_page(e, secs, idmap)
    for name, text in out.items():
        text, n = re.subn(r'<!--\s*CODE:(\S+?)\s*-->', code_block, text)
        n_code += n
        (ROOT / name).write_text(text, encoding='utf-8')
    print(f'Built {len(out)} pages, {n_code} code blocks')


if __name__ == '__main__':
    main()
