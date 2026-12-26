// Side quest - Speaker rescue, route B: ROSBot as a parking sensor (ESP32)
// The salvaged speaker beeps faster as the ultrasonic sensor gets closer to a wall.
//
// Needs a MAX98357A I2S amplifier board between the ESP32 and the speaker.
// NEVER wire a speaker straight to a GPIO pin.
//
// Wiring: amp VIN -> 5V rail, GND -> GND rail, BCLK -> GPIO16, LRC -> GPIO17, DIN -> GPIO32
//         speaker -> the amp's + and - outputs (neither one goes to GND!)
//         TRIG 23, ECHO 18 (via divider), as before. The motors stay off.

#include <driver/i2s.h>

const int TRIG = 23, ECHO = 18;
const int I2S_BCLK = 16, I2S_LRC = 17, I2S_DOUT = 32;
const int RATE = 16000;                 // audio samples per second

const float VOLUME  = 0.15;             // 0.0 .. 1.0 - start low, the 5 V rail is shared
const float FAR_CM  = 80.0;             // silent beyond this
const float NEAR_CM = 15.0;             // fastest beeping from here on

void audioSetup() {
  i2s_config_t cfg = {};
  cfg.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX);
  cfg.sample_rate = RATE;
  cfg.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
  cfg.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  cfg.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  cfg.dma_buf_count = 4;
  cfg.dma_buf_len = 256;
  cfg.tx_desc_auto_clear = true;        // play silence when we send nothing

  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = I2S_BCLK;
  pins.ws_io_num = I2S_LRC;
  pins.data_out_num = I2S_DOUT;
  pins.data_in_num = I2S_PIN_NO_CHANGE;

  if (i2s_driver_install(I2S_NUM_0, &cfg, 0, NULL) != ESP_OK ||
      i2s_set_pin(I2S_NUM_0, &pins) != ESP_OK) {
    Serial.println("I2S setup failed - check the pin numbers");
    while (true) delay(1000);
  }
}

// Play one sine tone. It fades in and out over 5 ms so it doesn't click.
void beep(float hz, int ms) {
  const int total = RATE * ms / 1000, fade = RATE * 5 / 1000;
  int16_t buf[128 * 2];                 // left + right for each sample
  int n = 0;
  while (n < total) {
    int count = min(128, total - n);
    for (int i = 0; i < count; i++, n++) {
      float edge = min(1.0f, min(n, total - n) / (float)fade);
      int16_t s = (int16_t)(sinf(2 * PI * hz * n / RATE) * 32767 * VOLUME * edge);
      buf[2 * i] = s;
      buf[2 * i + 1] = s;
    }
    size_t written;
    i2s_write(I2S_NUM_0, buf, count * 2 * sizeof(int16_t), &written, portMAX_DELAY);
  }
}

float readDistanceCm() {
  digitalWrite(TRIG, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  unsigned long t = pulseIn(ECHO, HIGH, 25000UL);
  if (t == 0) return -1;                // no echo
  return t * 0.0343 / 2.0;
}

void setup() {
  Serial.begin(115200);
  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);
  audioSetup();
  beep(660, 120); beep(880, 120); beep(1320, 180);   // "hello, I'm alive"
}

void loop() {
  float d = readDistanceCm();
  Serial.printf("distance: %.1f cm\n", d);
  if (d < 0 || d > FAR_CM) { delay(100); return; }   // nothing near: stay quiet

  beep(1000, 60);
  float closeness = constrain((d - NEAR_CM) / (FAR_CM - NEAR_CM), 0.0f, 1.0f);
  delay(80 + (int)(closeness * 620));                // near = short gap, far = long gap
}
