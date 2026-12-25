// Day 3 - ROSBot without ROS: autonomous obstacle avoider (ESP32)
// Drives forward; when something is closer than 25 cm it stops, looks left and
// right with the servo-mounted ultrasonic sensor, and turns towards open space.
//
// Pins: ENA 25, IN1 26, IN2 27 (left) | ENB 33, IN3 14, IN4 13 (right)
//       TRIG 23, ECHO 18 (via divider) | SERVO 19

const int ENA = 25, IN1 = 26, IN2 = 27;
const int ENB = 33, IN3 = 14, IN4 = 13;
const int TRIG = 23, ECHO = 18, SERVO_PIN = 19;
const int CH_L = 0, CH_R = 1, CH_SERVO = 4;

const int   CRUISE   = 140;   // forward PWM (0..255)
const int   TURN     = 150;   // turning PWM
const int   MAX_PWM  = 180;
const float SAFE_CM  = 25.0;
// Servo angles - check yours! On most mounts 90 looks straight ahead.
const int LOOK_AHEAD = 90, LOOK_LEFT = 160, LOOK_RIGHT = 20;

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

void setMotor(int en, int ch, int inA, int inB, int speed) {
  speed = constrain(speed, -MAX_PWM, MAX_PWM);
  digitalWrite(inA, speed > 0 ? HIGH : LOW);
  digitalWrite(inB, speed < 0 ? HIGH : LOW);
  pwmWrite(en, ch, abs(speed));
}
void drive(int left, int right) {
  setMotor(ENA, CH_L, IN1, IN2, left);
  setMotor(ENB, CH_R, IN3, IN4, right);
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
  if (t == 0) return 400;          // no echo = nothing near: treat as far away
  return t * 0.0343 / 2.0;
}

float lookAt(int angle) {
  servoWrite(angle);
  delay(350);                      // give the servo time to get there
  return readDistanceCm();
}

void setup() {
  Serial.begin(115200);
  int outs[] = {IN1, IN2, IN3, IN4, TRIG};
  for (int p : outs) pinMode(p, OUTPUT);
  pinMode(ECHO, INPUT);
  pwmSetup(ENA, CH_L, 5000, 8);
  pwmSetup(ENB, CH_R, 5000, 8);
  pwmSetup(SERVO_PIN, CH_SERVO, 50, 16);
  servoWrite(LOOK_AHEAD);
  drive(0, 0);
  delay(2000);
}

void loop() {
  float d = readDistanceCm();
  Serial.printf("ahead: %.1f cm\n", d);

  if (d > SAFE_CM) {
    drive(CRUISE, CRUISE);
    delay(60);
    return;
  }

  drive(0, 0);
  float left  = lookAt(LOOK_LEFT);
  float right = lookAt(LOOK_RIGHT);
  servoWrite(LOOK_AHEAD);
  Serial.printf("blocked! left %.0f cm, right %.0f cm\n", left, right);

  drive(-CRUISE, -CRUISE); delay(250);            // back off a little
  if (left > right) drive(-TURN, TURN);           // spin towards more space
  else              drive(TURN, -TURN);
  delay(400);
  drive(0, 0);
  delay(100);
}
