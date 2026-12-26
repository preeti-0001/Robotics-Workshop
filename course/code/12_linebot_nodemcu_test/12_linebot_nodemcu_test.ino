// LineBot without an Arduino UNO - wiring test (NodeMCU ESP8266)
// Prints the 3 IR sensors all the time. Motors move only when you ask:
//   1 = left motor forward   2 = left motor backward
//   3 = right motor forward  4 = right motor backward   (1 second each)
// Serial Monitor: 115200 baud. KEEP THE WHEELS OFF THE GROUND.
//
// Wiring: IN1->D1 IN2->D2 IN3->D3 IN4->D4 | ENA->D0 ENB->D8
//         IR L/C/R OUT -> D5/D6/D7, IR VCC -> 3V3 (never 5V), IR GND -> GND
//         L298N 5V -> VIN, L298N GND -> GND
// REMOVE the ENA and ENB jumper caps on the L298N.

const int ENA = D0, IN1 = D1, IN2 = D2;  // left motor  (OUT1/OUT2)
const int ENB = D8, IN3 = D3, IN4 = D4;  // right motor (OUT3/OUT4)
const int IR_L = D5, IR_C = D6, IR_R = D7;
const int TEST_SPEED = 150;              // out of 255

void stopMotors() {
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
}

void pulse(const char *name, int en, int on, int off) {
  Serial.println(name);
  digitalWrite(off, LOW);
  digitalWrite(on, HIGH);
  analogWrite(en, TEST_SPEED);
  delay(1000);
  stopMotors();
}

void setup() {
  int outs[] = {ENA, ENB, IN1, IN2, IN3, IN4};
  for (int p : outs) { digitalWrite(p, LOW); pinMode(p, OUTPUT); }
  analogWriteRange(255);
  stopMotors();
  pinMode(IR_L, INPUT); pinMode(IR_C, INPUT); pinMode(IR_R, INPUT);

  Serial.begin(115200);
  Serial.println("\nLineBot NodeMCU test: 1 = black, 0 = white. Send 1-4 to test a motor.");
}

void loop() {
  while (Serial.available()) {
    switch (Serial.read()) {
      case '1': pulse("LEFT forward",   ENA, IN1, IN2); break;
      case '2': pulse("LEFT backward",  ENA, IN2, IN1); break;
      case '3': pulse("RIGHT forward",  ENB, IN3, IN4); break;
      case '4': pulse("RIGHT backward", ENB, IN4, IN3); break;
    }
  }
  Serial.printf("L:%d  C:%d  R:%d\n", digitalRead(IR_L), digitalRead(IR_C), digitalRead(IR_R));
  delay(200);
}
