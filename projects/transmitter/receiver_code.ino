
#include <ESP8266WiFi.h>
#include <espnow.h>

// L298N motor driver pins
#define IN1 D1
#define IN2 D0
#define ENA D5

#define IN3 D7
#define IN4 D8
#define ENB D6

// Same data structure as transmitter
typedef struct {
  float pitch;
  float roll;
} GestureData;

GestureData receivedData;

unsigned long lastReceiveTime = 0;

const int forwardSpeed = 700;
const int turnSpeed = 450;

const float threshold = 15.0;

// Stop both motors
void stopCar() {
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, LOW);

  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
}

// Move forward
void moveForward() {
  digitalWrite(IN1, HIGH);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH);
  digitalWrite(IN4, LOW);

  analogWrite(ENA, forwardSpeed);
  analogWrite(ENB, forwardSpeed);
}

// Move backward
void moveBackward() {
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, HIGH);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, HIGH);

  analogWrite(ENA, forwardSpeed);
  analogWrite(ENB, forwardSpeed);
}

// Turn left
void turnLeft() {
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, HIGH);
  digitalWrite(IN3, HIGH);
  digitalWrite(IN4, LOW);

  analogWrite(ENA, turnSpeed);
  analogWrite(ENB, turnSpeed);
}

// Turn right
void turnRight() {
  digitalWrite(IN1, HIGH);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, HIGH);

  analogWrite(ENA, turnSpeed);
  analogWrite(ENB, turnSpeed);
}

// ESP-NOW receive callback
void onDataRecv(
  uint8_t *mac,
  uint8_t *incomingData,
  uint8_t len
) {
  if (len == sizeof(GestureData)) {
    memcpy(&receivedData, incomingData,
           sizeof(receivedData));

    lastReceiveTime = millis();
  }
}

void setup() {
  Serial.begin(115200);

  // Configure motor pins
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(ENA, OUTPUT);

  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
  pinMode(ENB, OUTPUT);

  analogWriteRange(1023);

  stopCar();

  // Initialize ESP-NOW
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();

  Serial.print("Car MAC Address: ");
  Serial.println(WiFi.macAddress());

  if (esp_now_init() != 0) {
    Serial.println("ESP-NOW initialization failed!");
    return;
  }

  esp_now_set_self_role(ESP_NOW_ROLE_SLAVE);

  esp_now_register_recv_cb(onDataRecv);

  Serial.println("Car Receiver Ready!");
}

void loop() {

  // Stop if communication is lost
  if (millis() - lastReceiveTime > 500) {
    stopCar();
    return;
  }

  float pitch = receivedData.pitch;
  float roll = receivedData.roll;

  Serial.print("Pitch: ");
  Serial.print(pitch);

  Serial.print(" | Roll: ");
  Serial.println(roll);

  // Gesture-based motor control
  if (pitch > threshold) {
    moveForward();
  }
  else if (pitch < -threshold) {
    moveBackward();
  }
  else if (roll > threshold) {
    turnRight();
  }
  else if (roll < -threshold) {
    turnLeft();
  }
  else {
    stopCar();
  }
}
