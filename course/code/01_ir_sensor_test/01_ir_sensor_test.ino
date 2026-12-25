// Day 1 - Read the 3 IR line sensors with an Arduino UNO
// Wiring:  IR-Left OUT -> A0   IR-Centre OUT -> A1   IR-Right OUT -> A2
//          every sensor VCC -> 5V, GND -> GND
// Open Tools > Serial Monitor at 9600 baud and move a sheet of paper with
// black tape under the sensors. Turn the little blue potentiometer until the
// green LED switches cleanly between black and white.

const int IR_L = A0;
const int IR_C = A1;
const int IR_R = A2;

void setup() {
  Serial.begin(9600);
  pinMode(IR_L, INPUT);
  pinMode(IR_C, INPUT);
  pinMode(IR_R, INPUT);
  Serial.println("IR sensor test - 1 = black (no reflection), 0 = white");
}

void loop() {
  // Most TCRT5000 / FC-51 modules output HIGH over BLACK and LOW over WHITE.
  // If yours is the other way round, remember it - you will need it on Day 2.
  Serial.print("L:");
  Serial.print(digitalRead(IR_L));
  Serial.print("  C:");
  Serial.print(digitalRead(IR_C));
  Serial.print("  R:");
  Serial.println(digitalRead(IR_R));
  delay(200);
}
