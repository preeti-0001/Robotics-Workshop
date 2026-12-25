// Gesture remote - NodeMCU ESP8266 + MPU-6050 held in your hand
// Tilt forward/back/left/right to drive LineBot. Press the FLASH button
// on the NodeMCU to switch LineBot into line-following (AUTO) mode.
//
// Wiring: MPU VCC->3V3  GND->GND  SDA->D2  SCL->D1
// Power : USB power bank or laptop USB
// Library: "MPU6050" by Electronic Cats (Library Manager)

#include <Wire.h>
#include <ESP8266WiFi.h>
#include <espnow.h>
#include <MPU6050.h>

MPU6050 mpu;

// Broadcast to every ESP-NOW receiver nearby. For a private link, put the MAC
// address printed by 05_linebot_radio here instead.
uint8_t receiverMAC[] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

typedef struct { char cmd; } RemoteMsg;   // must match the receiver
RemoteMsg msg;

const int BUTTON = D3;            // the FLASH button (GPIO0), LOW when pressed
const float TILT = 20.0;          // degrees of tilt before the robot moves

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON, INPUT_PULLUP);

  Wire.begin(D2, D1);             // SDA, SCL
  mpu.initialize();
  if (!mpu.testConnection()) {
    Serial.println("MPU6050 not found - check wiring");
    while (true) delay(100);
  }

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  if (esp_now_init() != 0) {
    Serial.println("ESP-NOW init failed");
    while (true) delay(100);
  }
  esp_now_set_self_role(ESP_NOW_ROLE_CONTROLLER);
  esp_now_add_peer(receiverMAC, ESP_NOW_ROLE_SLAVE, 1, NULL, 0);
  Serial.println("Gesture remote ready");
}

void loop() {
  int16_t ax, ay, az;
  mpu.getAcceleration(&ax, &ay, &az);

  float pitch = atan2(-ax, sqrt((float)ay * ay + (float)az * az)) * 180.0 / PI;
  float roll  = atan2(ay, az) * 180.0 / PI;

  if (digitalRead(BUTTON) == LOW) msg.cmd = 'A';      // line-follow mode
  else if (pitch >  TILT)         msg.cmd = 'F';
  else if (pitch < -TILT)         msg.cmd = 'B';
  else if (roll  >  TILT)         msg.cmd = 'R';
  else if (roll  < -TILT)         msg.cmd = 'L';
  else                            msg.cmd = 'S';

  esp_now_send(receiverMAC, (uint8_t *)&msg, sizeof(msg));

  Serial.printf("pitch %6.1f  roll %6.1f  -> %c\n", pitch, roll, msg.cmd);
  delay(50);                       // 20 messages per second
}
