// LineBot without an Arduino UNO - final firmware (NodeMCU ESP8266)
// One NodeMCU does everything: motors, 3 IR sensors and the gesture radio.
//  * AUTO   mode: PD line follower with 3 IR sensors
//  * MANUAL mode: commands F/B/L/R/S from the gesture remote (04_gesture_remote,
//                 unchanged) or from the USB Serial Monitor (115200 baud)
//  Commands:  A = start line following   F/B/L/R = drive   S = stop (manual)
//             X = emergency stop (any mode)
//
// Wiring: IN1->D1 IN2->D2 IN3->D3 IN4->D4 | ENA->D0 ENB->D8
//         IR L/C/R OUT -> D5/D6/D7, IR VCC -> 3V3 (never 5V), IR GND -> GND
//         L298N 5V -> VIN, L298N GND -> GND
// REMOVE the ENA and ENB jumper caps on the L298N.
// Run 12_linebot_nodemcu_test first.

#include <ESP8266WiFi.h>
#include <espnow.h>

// ---------------- Pins ----------------
const int ENA = D0, IN1 = D1, IN2 = D2;  // left motor  (OUT1/OUT2)
const int ENB = D8, IN3 = D3, IN4 = D4;  // right motor (OUT3/OUT4)
const int IR_L = D5, IR_C = D6, IR_R = D7;

// ---------------- Radio ----------------
typedef struct { char cmd; } RemoteMsg;   // must match the remote
volatile char radioCmd = 'S';
volatile bool radioFresh = false;

void onDataRecv(uint8_t *mac, uint8_t *data, uint8_t len) {
  if (len == sizeof(RemoteMsg)) {
    radioCmd = ((RemoteMsg *)data)->cmd;
    radioFresh = true;
  }
}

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
  int outs[] = {ENA, ENB, IN1, IN2, IN3, IN4};
  for (int p : outs) { digitalWrite(p, LOW); pinMode(p, OUTPUT); }
  analogWriteRange(255);
  drive(0, 0);
  pinMode(IR_L, INPUT); pinMode(IR_C, INPUT); pinMode(IR_R, INPUT);

  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  Serial.print("\nLineBot MAC: ");
  Serial.println(WiFi.macAddress());
  if (esp_now_init() == 0) {
    esp_now_set_self_role(ESP_NOW_ROLE_SLAVE);
    esp_now_register_recv_cb(onDataRecv);
  } else {
    Serial.println("ESP-NOW init failed: no gesture remote, USB commands still work");
  }
  Serial.println("LineBot ready. Send A to follow the line, F/B/L/R/S to drive, X to stop.");
}

void loop() {
  while (Serial.available()) handleCommand(toupper(Serial.read()));
  if (radioFresh) { radioFresh = false; handleCommand(radioCmd); }

  if (millis() - lastStepMs >= 5) {        // run the controller at a steady 200 Hz
    lastStepMs = millis();
    if (mode == AUTO) followLine();
    else              runManual();
  }
}
