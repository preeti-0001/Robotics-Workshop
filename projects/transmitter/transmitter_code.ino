
#include <Wire.h>
#include <ESP8266WiFi.h>
#include <espnow.h>
#include <MPU6050.h>

MPU6050 mpu;

// MAC address of the ESP8266 mounted on the car
uint8_t carMAC[] = {
  0x84, 0x1F, 0xE8, 0x2B, 0x68, 0x94
};

// Data structure shared by transmitter and receiver
typedef struct {
  float pitch;
  float roll;
} GestureData;

GestureData gesture;

int16_t ax, ay, az;

void setup() {
  Serial.begin(115200);

  // Initialize MPU6050
  Wire.begin(D7, D5);
  mpu.initialize();

  if (!mpu.testConnection()) {
    Serial.println("MPU6050 connection failed!");
    while (1) delay(100);
  }

  Serial.println("MPU6050 Connected!");

  // Initialize ESP-NOW
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();

  if (esp_now_init() != 0) {
    Serial.println("ESP-NOW initialization failed!");
    return;
  }

  esp_now_set_self_role(ESP_NOW_ROLE_CONTROLLER);

  if (esp_now_add_peer(
        carMAC,
        ESP_NOW_ROLE_SLAVE,
        1,
        NULL,
        0
      ) != 0) {
    Serial.println("Peer registration failed!");
    return;
  }

  Serial.println("Transmitter Ready!");
}

void loop() {

  // Read accelerometer values
  mpu.getAcceleration(&ax, &ay, &az);

  // Calculate pitch and roll
  gesture.pitch =
      atan2(-ax, sqrt((float)ay * ay +
                      (float)az * az)) * 180.0 / PI;

  gesture.roll =
      atan2(ay, az) * 180.0 / PI;

  // Send gesture data to car
  uint8_t result = esp_now_send(
      carMAC,
      (uint8_t *)&gesture,
      sizeof(gesture)
  );

  // Display values
  Serial.print("Pitch: ");
  Serial.print(gesture.pitch);

  Serial.print(" | Roll: ");
  Serial.print(gesture.roll);

  Serial.print(" | Send: ");
  Serial.println(result == 0 ? "OK" : "FAILED");

  delay(50);
}
