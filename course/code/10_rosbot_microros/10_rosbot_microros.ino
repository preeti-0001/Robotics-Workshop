// ROSBot firmware - ESP32 + micro-ROS over WiFi
//
//  Subscribes  /cmd_vel      geometry_msgs/msg/Twist   (drive the robot)
//              /servo_angle  std_msgs/msg/Int32        (point the ultrasonic, 0..180)
//  Publishes   /distance     std_msgs/msg/Float32      (cm, -1 = no echo)   10 Hz
//              /yaw          std_msgs/msg/Float32      (degrees, from the gyro)
//              /left_ticks   std_msgs/msg/Int32        (encoder counts)
//              /right_ticks  std_msgs/msg/Int32
//
// Needs: the micro_ros_arduino library (the release that matches your ROS 2
//        distro, e.g. a "-jazzy" tag) and the "esp32 by Espressif" boards
//        package 2.0.x (micro_ros_arduino's prebuilt library targets 2.0.x).
// Start the agent on the laptop FIRST, then press EN (reset) on the ESP32.
// Built-in LED: blinking = looking for the agent, solid = connected.

#include <micro_ros_arduino.h>
#include <WiFi.h>
#include <Wire.h>
#include <rcl/rcl.h>
#include <rcl/error_handling.h>
#include <rclc/rclc.h>
#include <rclc/executor.h>
#include <rmw_microros/rmw_microros.h>
#include <geometry_msgs/msg/twist.h>
#include <std_msgs/msg/float32.h>
#include <std_msgs/msg/int32.h>

// ================== EDIT THESE ==================
char WIFI_SSID[] = "YOUR_WIFI_NAME";
char WIFI_PASS[] = "YOUR_WIFI_PASSWORD";
IPAddress AGENT_IP(192, 168, 1, 100);     // laptop running the micro-ROS agent
const size_t AGENT_PORT = 8888;
// ================================================

// ---- Pins ----
const int ENA = 25, IN1 = 26, IN2 = 27;   // left motor
const int ENB = 33, IN3 = 14, IN4 = 13;   // right motor
const int TRIG = 23, ECHO = 18;           // HC-SR04 (ECHO through the 1k/2k divider)
const int SERVO_PIN = 19;
const int ENC_L = 34, ENC_R = 35;         // encoder sensors (3.3 V!)
const int LED_PIN = 2;
const int CH_L = 0, CH_R = 1, CH_SERVO = 4;

// ---- Robot geometry & limits: measure and adjust ----
const float TRACK_WIDTH = 0.13;   // m between the two wheels
const float MAX_SPEED   = 0.40;   // m/s the robot reaches at MAX_PWM
const int   MAX_PWM     = 180;    // cap: TT motors are ~6 V motors
const int   MIN_PWM     = 70;     // below this the motors only hum
const float STOP_CM     = 15.0;   // refuse to drive forward closer than this
const unsigned long CMD_TIMEOUT_MS = 500;

// ---- micro-ROS objects ----
rcl_allocator_t allocator;
rclc_support_t support;
rcl_node_t node;
rclc_executor_t executor;
rcl_timer_t timer;
rcl_subscription_t cmd_sub, servo_sub;
rcl_publisher_t dist_pub, yaw_pub, left_pub, right_pub;
geometry_msgs__msg__Twist cmd_msg;
std_msgs__msg__Int32 servo_msg, left_msg, right_msg;
std_msgs__msg__Float32 dist_msg, yaw_msg;

#define RCCHECK(fn) { rcl_ret_t rc = (fn); if (rc != RCL_RET_OK) errorLoop(); }
#define RCSOFTCHECK(fn) { rcl_ret_t rc = (fn); (void)rc; }

// ---- Robot state ----
volatile float targetV = 0, targetW = 0;
volatile unsigned long lastCmdMs = 0;
float lastDistance = -1;
float yawDeg = 0, gyroBiasZ = 0;
unsigned long lastImuUs = 0;
volatile long ticksL = 0, ticksR = 0;
volatile int dirL = 1, dirR = 1;          // single-channel encoders: sign comes from the motor command
volatile unsigned long lastTL = 0, lastTR = 0;

// ================= Hardware helpers =================
void pwmSetup(int pin, int ch, int freq, int bits) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttachChannel(pin, freq, bits, ch);
#else
  ledcSetup(ch, freq, bits);
  ledcAttachPin(pin, ch);
#endif
}
void pwmWrite(int pin, int ch, uint32_t duty) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(pin, duty);
#else
  ledcWrite(ch, duty);
#endif
}

void setMotor(int en, int ch, int inA, int inB, int pwm) {
  pwm = constrain(pwm, -MAX_PWM, MAX_PWM);
  digitalWrite(inA, pwm > 0 ? HIGH : LOW);
  digitalWrite(inB, pwm < 0 ? HIGH : LOW);
  pwmWrite(en, ch, abs(pwm));
}

// m/s -> PWM, with a minimum so slow commands still move the wheels
int speedToPwm(float s) {
  if (fabs(s) < 0.01) return 0;
  int pwm = (int)(fabs(s) / MAX_SPEED * MAX_PWM);
  pwm = constrain(pwm, MIN_PWM, MAX_PWM);
  return s > 0 ? pwm : -pwm;
}

void servoWrite(int angle) {
  int us = map(constrain(angle, 0, 180), 0, 180, 500, 2400);
  pwmWrite(SERVO_PIN, CH_SERVO, (uint32_t)us * 65535UL / 20000UL);
}

float readDistanceCm() {
  digitalWrite(TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  unsigned long t = pulseIn(ECHO, HIGH, 25000UL);
  if (t == 0) return -1;
  return t * 0.0343 / 2.0;
}

void IRAM_ATTR isrL() { unsigned long t = micros(); if (t - lastTL > 1500) { ticksL += dirL; lastTL = t; } }
void IRAM_ATTR isrR() { unsigned long t = micros(); if (t - lastTR > 1500) { ticksR += dirR; lastTR = t; } }

// ---- IMU (MPU-6050 / 6500 / 9250, raw registers) ----
const uint8_t MPU = 0x68;
void mpuWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU); Wire.write(reg); Wire.write(val); Wire.endTransmission();
}
float readGyroZ() {                       // deg/s
  Wire.beginTransmission(MPU); Wire.write(0x47); Wire.endTransmission(false);
  Wire.requestFrom(MPU, (uint8_t)2);
  int16_t hi = Wire.read();
  int16_t lo = Wire.read();
  int16_t raw = (hi << 8) | lo;
  return raw / 131.0;
}
void imuInit() {
  Wire.begin(21, 22);
  mpuWrite(0x6B, 0x00);
  delay(100);
  float sum = 0;
  for (int i = 0; i < 400; i++) { sum += readGyroZ(); delay(5); }   // keep still!
  gyroBiasZ = sum / 400;
  lastImuUs = micros();
}
void imuUpdate() {
  unsigned long now = micros();
  float dt = (now - lastImuUs) / 1e6;
  lastImuUs = now;
  float gz = readGyroZ() - gyroBiasZ;
  if (fabs(gz) < 0.5) gz = 0;
  yawDeg += gz * dt;
  if (yawDeg > 180) yawDeg -= 360;
  if (yawDeg < -180) yawDeg += 360;
}

void stopMotors() {
  setMotor(ENA, CH_L, IN1, IN2, 0);
  setMotor(ENB, CH_R, IN3, IN4, 0);
}

// Differential drive: turn (v, w) into left/right wheel speeds
void applyDrive() {
  float v = targetV, w = targetW;
  if (millis() - lastCmdMs > CMD_TIMEOUT_MS) { v = 0; w = 0; }         // no commands -> stop
  if (v > 0 && lastDistance > 0 && lastDistance < STOP_CM) v = 0;       // obstacle ahead
  float left  = v - w * TRACK_WIDTH / 2.0;
  float right = v + w * TRACK_WIDTH / 2.0;
  int pl = speedToPwm(left), pr = speedToPwm(right);
  if (pl != 0) dirL = pl > 0 ? 1 : -1;
  if (pr != 0) dirR = pr > 0 ? 1 : -1;
  setMotor(ENA, CH_L, IN1, IN2, pl);
  setMotor(ENB, CH_R, IN3, IN4, pr);
}

void errorLoop() {
  stopMotors();
  while (true) { digitalWrite(LED_PIN, !digitalRead(LED_PIN)); delay(100); }   // fast blink = error
}

// ================= ROS callbacks =================
void cmdCallback(const void *msgin) {
  const geometry_msgs__msg__Twist *m = (const geometry_msgs__msg__Twist *)msgin;
  targetV = m->linear.x;
  targetW = m->angular.z;
  lastCmdMs = millis();
}

void servoCallback(const void *msgin) {
  const std_msgs__msg__Int32 *m = (const std_msgs__msg__Int32 *)msgin;
  servoWrite(m->data);
}

void timerCallback(rcl_timer_t *t, int64_t last_call_time) {
  (void)last_call_time;
  if (t == NULL) return;
  lastDistance = readDistanceCm();
  dist_msg.data = lastDistance;
  yaw_msg.data = yawDeg;
  noInterrupts();
  left_msg.data = ticksL;
  right_msg.data = ticksR;
  interrupts();
  RCSOFTCHECK(rcl_publish(&dist_pub, &dist_msg, NULL));
  RCSOFTCHECK(rcl_publish(&yaw_pub, &yaw_msg, NULL));
  RCSOFTCHECK(rcl_publish(&left_pub, &left_msg, NULL));
  RCSOFTCHECK(rcl_publish(&right_pub, &right_msg, NULL));
}

// ================= setup / loop =================
void setup() {
  pinMode(LED_PIN, OUTPUT);
  int outs[] = {IN1, IN2, IN3, IN4, TRIG};
  for (int p : outs) pinMode(p, OUTPUT);
  pinMode(ECHO, INPUT);
  pinMode(ENC_L, INPUT);
  pinMode(ENC_R, INPUT);
  pwmSetup(ENA, CH_L, 5000, 8);
  pwmSetup(ENB, CH_R, 5000, 8);
  pwmSetup(SERVO_PIN, CH_SERVO, 50, 16);
  stopMotors();
  servoWrite(90);
  attachInterrupt(digitalPinToInterrupt(ENC_L), isrL, RISING);
  attachInterrupt(digitalPinToInterrupt(ENC_R), isrR, RISING);
  imuInit();

  set_microros_wifi_transports(WIFI_SSID, WIFI_PASS, AGENT_IP, AGENT_PORT);
  while (rmw_uros_ping_agent(200, 3) != RMW_RET_OK) {      // wait for the agent
    digitalWrite(LED_PIN, !digitalRead(LED_PIN));
    delay(300);
  }
  digitalWrite(LED_PIN, HIGH);

  allocator = rcl_get_default_allocator();
  RCCHECK(rclc_support_init(&support, 0, NULL, &allocator));
  RCCHECK(rclc_node_init_default(&node, "rosbot", "", &support));

  RCCHECK(rclc_subscription_init_default(&cmd_sub, &node,
          ROSIDL_GET_MSG_TYPE_SUPPORT(geometry_msgs, msg, Twist), "cmd_vel"));
  RCCHECK(rclc_subscription_init_default(&servo_sub, &node,
          ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "servo_angle"));
  RCCHECK(rclc_publisher_init_default(&dist_pub, &node,
          ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "distance"));
  RCCHECK(rclc_publisher_init_default(&yaw_pub, &node,
          ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Float32), "yaw"));
  RCCHECK(rclc_publisher_init_default(&left_pub, &node,
          ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "left_ticks"));
  RCCHECK(rclc_publisher_init_default(&right_pub, &node,
          ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "right_ticks"));

  RCCHECK(rclc_timer_init_default(&timer, &support, RCL_MS_TO_NS(100), timerCallback));

  RCCHECK(rclc_executor_init(&executor, &support.context, 3, &allocator));
  RCCHECK(rclc_executor_add_subscription(&executor, &cmd_sub, &cmd_msg, &cmdCallback, ON_NEW_DATA));
  RCCHECK(rclc_executor_add_subscription(&executor, &servo_sub, &servo_msg, &servoCallback, ON_NEW_DATA));
  RCCHECK(rclc_executor_add_timer(&executor, &timer));
}

void loop() {
  rclc_executor_spin_some(&executor, RCL_MS_TO_NS(10));
  imuUpdate();
  applyDrive();
}
