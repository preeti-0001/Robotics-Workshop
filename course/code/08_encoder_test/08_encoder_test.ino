// Day 3 - Wheel encoders: count disc slots and measure speed (ESP32)
// Best: a U-shaped LM393 slot sensor with the disc edge running through it.
// Workaround: an HW-201 facing the disc 3-5 mm away, with the spokes painted white.
// Wiring: left encoder sensor OUT -> GPIO34, right -> GPIO35, VCC -> 3V3 (!), GND -> GND
// Motors as in the ROSBot wiring (ENA 25, IN1 26, IN2 27, ENB 33, IN3 14, IN4 13).

const int ENC_L = 34, ENC_R = 35;
const int ENA = 25, IN1 = 26, IN2 = 27;
const int ENB = 33, IN3 = 14, IN4 = 13;
const int CH_L = 0, CH_R = 1;

const int   STRIPES      = 20;      // number of SLOTS on your disc - count them!
const float WHEEL_DIAM_M = 0.065;   // 65 mm TT wheel
const float M_PER_TICK   = PI * WHEEL_DIAM_M / STRIPES;

volatile long ticksL = 0, ticksR = 0;
volatile unsigned long lastL = 0, lastR = 0;

// Interrupt service routines: keep them tiny. IRAM_ATTR puts them in fast RAM.
void IRAM_ATTR isrL() {
  unsigned long t = micros();
  if (t - lastL > 1500) { ticksL++; lastL = t; }   // ignore glitches < 1.5 ms apart
}
void IRAM_ATTR isrR() {
  unsigned long t = micros();
  if (t - lastR > 1500) { ticksR++; lastR = t; }
}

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

int pwm = 0;    // type a number 0..200 in the Serial Monitor to change speed

void setup() {
  Serial.begin(115200);
  pinMode(ENC_L, INPUT);
  pinMode(ENC_R, INPUT);
  attachInterrupt(digitalPinToInterrupt(ENC_L), isrL, RISING);
  attachInterrupt(digitalPinToInterrupt(ENC_R), isrR, RISING);

  pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);   // both forward
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  pwmSetup(ENA, CH_L, 5000, 8);
  pwmSetup(ENB, CH_R, 5000, 8);
  Serial.println("Turn a wheel by hand, or type a PWM value (e.g. 120) and press Enter.");
}

void loop() {
  if (Serial.available()) {
    pwm = constrain(Serial.parseInt(), 0, 200);
    while (Serial.available()) Serial.read();
  }
  pwmWrite(ENA, CH_L, pwm);
  pwmWrite(ENB, CH_R, pwm);

  static long prevL = 0, prevR = 0;
  static unsigned long prevMs = 0;
  if (millis() - prevMs >= 500) {
    float dt = (millis() - prevMs) / 1000.0;
    prevMs = millis();
    noInterrupts();
    long l = ticksL, r = ticksR;
    interrupts();
    float rpmL = (l - prevL) / (float)STRIPES / dt * 60.0;
    float rpmR = (r - prevR) / (float)STRIPES / dt * 60.0;
    prevL = l; prevR = r;
    Serial.printf("PWM %3d | ticks L %6ld R %6ld | RPM L %5.1f R %5.1f | distance L %.2f m R %.2f m\n",
                  pwm, l, r, rpmL, rpmR, l * M_PER_TICK, r * M_PER_TICK);
  }
}
