// Simple line follower - NodeMCU ESP8266, L298N, 3 IR sensors
// Starts by itself 3 seconds after power-on. No remote, no typing.
// Same wiring as sketch 12. Black = 1, white = 0.

const int ENA = D0, IN1 = D2, IN2 = D1;    // left motor
const int ENB = D8, IN3 = D3, IN4 = D4;    // right motor
const int IR_L = D5, IR_C = D6, IR_R = D7;

const int SPEED = 110;        // straight speed (0-255)
const int TURN_SPEED = 120;   // speed of the outer wheel in a turn

int lastTurn = 0;             // -1 = left, 1 = right, 0 = none yet

// Both wheels only go forward here. 0 = that wheel stops.
void drive(int left, int right) {
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  analogWrite(ENA, left);
  analogWrite(ENB, right);
}

void turnLeft()  { drive(0, TURN_SPEED); lastTurn = -1; }
void turnRight() { drive(TURN_SPEED, 0); lastTurn = 1; }

void setup() {
  int outs[] = {ENA, ENB, IN1, IN2, IN3, IN4};
  for (int p : outs) { digitalWrite(p, LOW); pinMode(p, OUTPUT); }
  analogWriteRange(255);
  pinMode(IR_L, INPUT); pinMode(IR_C, INPUT); pinMode(IR_R, INPUT);
  delay(3000);                // time to put the robot on the line
}

void loop() {
  bool L = digitalRead(IR_L);
  bool C = digitalRead(IR_C);
  bool R = digitalRead(IR_R);

  if (L && C && R)        drive(0, 0);          // all black (or lifted up): stop
  else if (L && !R)       turnLeft();           // line is on the left
  else if (R && !L)       turnRight();          // line is on the right
  else if (C)             drive(SPEED, SPEED);  // line is in the middle
  else if (lastTurn < 0)  turnLeft();           // line lost: keep turning the last way
  else if (lastTurn > 0)  turnRight();
  else                    drive(0, 0);          // no line seen yet: wait

  delay(5);
}
