
#include <Wire.h>
#include <Adafruit_MPU6050.h>
#include <Adafruit_Sensor.h>

Adafruit_MPU6050 mpu;

void setup() {
  Serial.begin(115200);

  // Initialize I2C
  Wire.begin(D7, D5);  // SDA, SCL

  // Initialize MPU6050
  if (!mpu.begin()) {
    Serial.println("MPU6050 not detected!");
    while (1) {
      delay(10);
    }
  }

  Serial.println("MPU6050 initialized successfully!");
}

void loop() {
  sensors_event_t a, g, temp;

  // Read sensor data
  mpu.getEvent(&a, &g, &temp);

  Serial.print("Acceleration (m/s^2): ");
  Serial.print("X: "); Serial.print(a.acceleration.x);
  Serial.print(" Y: "); Serial.print(a.acceleration.y);
  Serial.print(" Z: "); Serial.println(a.acceleration.z);

  Serial.print("Gyroscope (rad/s): ");
  Serial.print("X: "); Serial.print(g.gyro.x);
  Serial.print(" Y: "); Serial.print(g.gyro.y);
  Serial.print(" Z: "); Serial.println(g.gyro.z);

  Serial.print("Temperature: ");
  Serial.print(temp.temperature);
  Serial.println(" °C");

  Serial.println("-------------------------");

  delay(500);
}
