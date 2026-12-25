// LineBot - final firmware (Arduino UNO)
//  * AUTO   mode: PD line follower with 3 IR sensors
//  * MANUAL mode: commands F/B/L/R/S from the gesture remote (via the NodeMCU
//                 radio on D12) or from the USB Serial Monitor
//  Commands:  A = start line following   F/B/L/R = drive   S = stop (manual)
//             X = emergency stop (any mode)
//
// Wiring: ENA->D5 IN1->D7 IN2->D8 | ENB->D6 IN3->D9 IN4->D10
//         IR L/C/R -> A0/A1/A2     | NodeMCU D4 (TX) -> UNO D12, common GND
//         Optional status LEDs (each through a 1 kOhm resistor to GND):
//         green -> D2 (AUTO), red -> D4 (stopped)

#include <SoftwareSerial.h>

// ---------------- Pins ----------------
const int ENA = 5, IN1 = 7, IN2 = 8;     // left motor  (OUT1/OUT2)
const int ENB = 6, IN3 = 9, IN4 = 10;    // right motor (OUT3/OUT4)
const int IR_L = A0, IR_C = A1, IR_R = A2;
SoftwareSerial radio(12, 11);            // RX = D12, TX = D11 (not used)
const int LED_AUTO = 2, LED_STOP = 4;    // optional status LEDs

// ---------------- Tuning ----------------
const bool LINE_IS_HIGH = true;   // false if your sensors read 0 over black
int   BASE_SPEED = 110;           // start slow, raise once it tracks well
float KP = 40;                    // proportional gain
float KD = 30;                    // derivative gain
const int MAX_PWM = 200;          // TT motors are ~6 V motors: never full 10 V
const int MANUAL_SPEED = 150;
const int TURN_SPEED   = 120;
const bool STOP_ON_ALL_BLACK = true;  // a thick black bar = finish line

// ---------------- State ----------------
enum Mode { AUTO, MANUAL };
Mode mode = MANUAL;               // start stopped and safe
char manualCmd = 'S';
unsigned long lastCmdMs = 0;
unsigned long lastStepMs = 0;
float lastError = 0;

void setMotor(int en, int inA, int inB, int speed) {
  speed = constrain(speed, -MAX_PWM, MAX_PWM);
  digitalWrite(inA, speed > 0 ? HIGH : LOW);
  digitalWrite(inB, speed < 0 ? HIGH : LOW);
  analogWrite(en, abs(speed));
}

void drive(int left, int right) {
  setMotor(ENA, IN1, IN2, left);
  setMotor(ENB, IN3, IN4, right);
}

bool onLine(int pin) {
  return digitalRead(pin) == (LINE_IS_HIGH ? HIGH : LOW);
}

// --- PD line follower: error is -2 (line far left) ... +2 (line far right)
void followLine() {
  bool l = onLine(IR_L), c = onLine(IR_C), r = onLine(IR_R);
  float error;

  if (l && c && r) {                       // all black
    if (STOP_ON_ALL_BLACK) { drive(0, 0); mode = MANUAL; manualCmd = 'S'; return; }
    error = 0;
  }
  else if (l && !c && !r) error = -2;
  else if (l && c)        error = -1;
  else if (c && !l && !r) error = 0;
  else if (c && r)        error = 1;
  else if (r && !c && !l) error = 2;
  else if (l && r)        error = 0;       // odd reading, go straight
  else                    error = (lastError < 0) ? -3 : 3;  // line lost: keep turning the last way

  float correction = KP * error + KD * (error - lastError);
  lastError = error;
  drive(BASE_SPEED + correction, BASE_SPEED - correction);
}

void handleCommand(char cmd) {
  switch (cmd) {
    case 'A': mode = AUTO; lastError = 0; Serial.println("AUTO: line following"); break;
    case 'X': mode = MANUAL; manualCmd = 'S'; drive(0, 0); Serial.println("EMERGENCY STOP"); break;
    case 'S':
      if (mode == MANUAL) { manualCmd = 'S'; lastCmdMs = millis(); }
      break;                               // the remote sends S when level: ignore it in AUTO
    case 'F': case 'B': case 'L': case 'R':
      mode = MANUAL; manualCmd = cmd; lastCmdMs = millis();   // any drive command = manual override
      break;
  }
}

void runManual() {
  if (millis() - lastCmdMs > 500) manualCmd = 'S';  // link lost -> stop
  switch (manualCmd) {
    case 'F': drive(MANUAL_SPEED, MANUAL_SPEED);   break;
    case 'B': drive(-MANUAL_SPEED, -MANUAL_SPEED); break;
    case 'L': drive(-TURN_SPEED, TURN_SPEED);      break;
    case 'R': drive(TURN_SPEED, -TURN_SPEED);      break;
    default:  drive(0, 0);
  }
}

void setup() {
  Serial.begin(9600);
  radio.begin(9600);
  int outs[] = {ENA, IN1, IN2, ENB, IN3, IN4};
  for (int p : outs) pinMode(p, OUTPUT);
  pinMode(IR_L, INPUT); pinMode(IR_C, INPUT); pinMode(IR_R, INPUT);
  pinMode(LED_AUTO, OUTPUT); pinMode(LED_STOP, OUTPUT);
  drive(0, 0);
  Serial.println("LineBot ready. Send A to follow the line, F/B/L/R/S to drive, X to stop.");
}

void loop() {
  while (Serial.available()) handleCommand(toupper(Serial.read()));
  while (radio.available())  handleCommand(radio.read());

  if (millis() - lastStepMs >= 5) {        // run the controller at a steady 200 Hz
    lastStepMs = millis();
    if (mode == AUTO) followLine();
    else              runManual();
    digitalWrite(LED_AUTO, mode == AUTO ? HIGH : LOW);
    digitalWrite(LED_STOP, (mode == MANUAL && manualCmd == 'S') ? HIGH : LOW);
  }
}
