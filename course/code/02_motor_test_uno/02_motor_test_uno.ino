// Day 2 - Drive both motors through the L298N with an Arduino UNO
// Wiring: ENA->D5  IN1->D7  IN2->D8   (left motor on OUT1/OUT2)
//         ENB->D6  IN3->D9  IN4->D10  (right motor on OUT3/OUT4)
//         REMOVE the ENA and ENB jumpers on the L298N so PWM can control speed.
// Lift the robot so the wheels spin in the air for the first test!

const int ENA = 5, IN1 = 7, IN2 = 8;    // left motor
const int ENB = 6, IN3 = 9, IN4 = 10;   // right motor

// speed: -255 (full reverse) ... 0 (stop) ... +255 (full forward)
void setMotor(int en, int inA, int inB, int speed) {
  speed = constrain(speed, -255, 255);
  digitalWrite(inA, speed > 0 ? HIGH : LOW);
  digitalWrite(inB, speed < 0 ? HIGH : LOW);
  analogWrite(en, abs(speed));
}

void drive(int left, int right) {
  setMotor(ENA, IN1, IN2, left);
  setMotor(ENB, IN3, IN4, right);
}

void setup() {
  Serial.begin(9600);
  int pins[] = {ENA, IN1, IN2, ENB, IN3, IN4};
  for (int p : pins) pinMode(p, OUTPUT);
  drive(0, 0);
  delay(2000);                     // time to put the robot down
}

void loop() {
  Serial.println("Forward");     drive(150, 150);   delay(2000);
  Serial.println("Stop");        drive(0, 0);       delay(1000);
  Serial.println("Backward");    drive(-150, -150); delay(2000);
  Serial.println("Spin left");   drive(-130, 130);  delay(1000);
  Serial.println("Spin right");  drive(130, -130);  delay(1000);
  Serial.println("Stop");        drive(0, 0);       delay(2000);
  // If one wheel turns the wrong way: swap that motor's two wires on the L298N.
}
