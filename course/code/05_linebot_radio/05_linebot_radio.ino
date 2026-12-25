// LineBot radio - NodeMCU ESP8266 mounted on LineBot
// Receives ESP-NOW messages from the gesture remote and forwards the command
// letter to the Arduino UNO over a one-way serial link.
//
// Wiring: NodeMCU D4 (Serial1 TX) -> UNO D12
//         NodeMCU VIN -> L298N 5V,  NodeMCU GND -> common GND
// Serial1 on the ESP8266 can only transmit, on GPIO2 = D4. That is all we need,
// and it keeps the USB Serial port free for debugging.

#include <ESP8266WiFi.h>
#include <espnow.h>

typedef struct { char cmd; } RemoteMsg;   // must match the remote

volatile char lastCmd = 'S';
volatile bool fresh = false;

void onDataRecv(uint8_t *mac, uint8_t *data, uint8_t len) {
  if (len == sizeof(RemoteMsg)) {
    lastCmd = ((RemoteMsg *)data)->cmd;
    fresh = true;
  }
}

void setup() {
  Serial.begin(115200);     // USB debug
  Serial1.begin(9600);      // to the UNO (D4 -> D12)

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  Serial.print("LineBot radio MAC: ");
  Serial.println(WiFi.macAddress());

  if (esp_now_init() != 0) {
    Serial.println("ESP-NOW init failed");
    while (true) delay(100);
  }
  esp_now_set_self_role(ESP_NOW_ROLE_SLAVE);
  esp_now_register_recv_cb(onDataRecv);
  Serial.println("Waiting for the gesture remote...");
}

void loop() {
  if (fresh) {
    fresh = false;
    char c = lastCmd;
    Serial1.write(c);       // forward to the UNO
    Serial.println(c);
  }
}
