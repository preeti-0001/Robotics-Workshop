// Day 3 - Read the IMU with plain I2C (works for MPU-6050, MPU-6500 and MPU-9250)
// Wiring (ESP32): VCC -> 3V3, GND -> GND, SDA -> GPIO21, SCL -> GPIO22
// On an Arduino UNO (or Nano) use SDA -> A4, SCL -> A5 and call Wire.begin() with no pins.
//
// Prints pitch & roll (from the accelerometer) and yaw (integrated gyroscope).
// Keep the robot STILL for the first 2 seconds while the gyro is calibrated.

#include <Wire.h>

const uint8_t MPU = 0x68;           // 0x69 if the AD0 pin is pulled HIGH
float gyroBiasZ = 0;
float yawDeg = 0;
unsigned long lastUs;

void mpuWrite(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  Wire.write(val);
  Wire.endTransmission();
}

int16_t next16() {                  // registers come as HIGH byte, then LOW byte
  int16_t hi = Wire.read();
  int16_t lo = Wire.read();
  return (hi << 8) | lo;
}

// Reads 14 bytes starting at ACCEL_XOUT_H: ax ay az temp gx gy gz
void mpuRead(float &ax, float &ay, float &az, float &gz) {
  Wire.beginTransmission(MPU);
  Wire.write(0x3B);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU, (uint8_t)14);
  ax = next16() / 16384.0;          // +-2 g range  -> 16384 counts per g
  ay = next16() / 16384.0;
  az = next16() / 16384.0;
  next16();                         // temperature (ignored)
  next16();                         // gyro x
  next16();                         // gyro y
  gz = next16() / 131.0;            // +-250 deg/s -> 131 counts per deg/s
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);               // SDA, SCL
  mpuWrite(0x6B, 0x00);             // wake up (it starts in sleep mode)
  delay(100);

  Wire.beginTransmission(MPU);
  Wire.write(0x75);                 // WHO_AM_I register
  Wire.endTransmission(false);
  Wire.requestFrom(MPU, (uint8_t)1);
  uint8_t id = Wire.read();
  Serial.printf("WHO_AM_I = 0x%02X  (0x68 MPU-6050, 0x70 MPU-6500, 0x71 MPU-9250)\n", id);

  Serial.println("Calibrating gyro - keep still...");
  float ax, ay, az, gz, sum = 0;
  for (int i = 0; i < 400; i++) { mpuRead(ax, ay, az, gz); sum += gz; delay(5); }
  gyroBiasZ = sum / 400;
  lastUs = micros();
}

void loop() {
  float ax, ay, az, gz;
  mpuRead(ax, ay, az, gz);

  unsigned long now = micros();
  float dt = (now - lastUs) / 1e6;
  lastUs = now;

  gz -= gyroBiasZ;
  if (fabs(gz) < 0.5) gz = 0;       // ignore tiny noise so yaw does not drift
  yawDeg += gz * dt;

  float pitch = atan2(-ax, sqrt(ay * ay + az * az)) * 180.0 / PI;
  float roll  = atan2(ay, az) * 180.0 / PI;

  static unsigned long lastPrint = 0;
  if (millis() - lastPrint > 100) {
    lastPrint = millis();
    Serial.printf("pitch:%6.1f  roll:%6.1f  yaw:%7.1f\n", pitch, roll, yawDeg);
  }
}
