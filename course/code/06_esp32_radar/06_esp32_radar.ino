// Day 3 - Ultrasonic "radar": HC-SR04 mounted on an SG90 servo (ESP32)
// Wiring: TRIG -> GPIO23, ECHO -> 1k/2k divider -> GPIO18, HC-SR04 VCC -> 5V
//         Servo signal (orange) -> GPIO19, red -> 5V, brown -> GND
// Serial Monitor @115200 prints  angle,distance  pairs (try the Serial Plotter!)

const int TRIG = 23, ECHO = 18, SERVO_PIN = 19;
const int CH_SERVO = 4;                 // LEDC channel for the servo

// ---- LEDC helpers that work on ESP32 Arduino core 2.x and 3.x ----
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

// A hobby servo wants a pulse every 20 ms (50 Hz): 0.5 ms = 0 deg ... 2.4 ms = 180 deg
void servoWrite(int angle) {
  angle = constrain(angle, 0, 180);
  int us = map(angle, 0, 180, 500, 2400);
  pwmWrite(SERVO_PIN, CH_SERVO, (uint32_t)us * 65535UL / 20000UL);
}

// Returns distance in cm, or -1 if no echo came back (nothing within ~4 m)
float readDistanceCm() {
  digitalWrite(TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  unsigned long t = pulseIn(ECHO, HIGH, 25000UL);   // microseconds
  if (t == 0) return -1;
  return t * 0.0343 / 2.0;     // speed of sound 343 m/s, there and back
}

void setup() {
  Serial.begin(115200);
  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);
  pwmSetup(SERVO_PIN, CH_SERVO, 50, 16);
  servoWrite(90);
  delay(500);
}

void loop() {
  for (int a = 20; a <= 160; a += 10) { servoWrite(a); delay(120); report(a); }
  for (int a = 160; a >= 20; a -= 10) { servoWrite(a); delay(120); report(a); }
}

void report(int angle) {
  Serial.print(angle);
  Serial.print(",");
  Serial.println(readDistanceCm());
}
