// OUANZAR SL-R1 motor/sensor node for ESP32-S3-DevKitC-1 (Arduino core).
// Library required: "WebSockets" by Markus Sattler.
// NOT TESTED ON HARDWARE. Test with wheels off the ground, motor power disconnected first.
// MOTORS_ENABLED stays 0 until the wiring and the hardware E-stop have been checked.
#include <WiFi.h>
#include <WebSocketsClient.h>
#include <mbedtls/md.h>
#include <esp_random.h>
#include "protocol.h"
#include "secrets.h"

#define MOTORS_ENABLED 0
// Example pins - adapt to the real driver board.
const int PIN_L_PWM = 4, PIN_L_DIR = 5, PIN_R_PWM = 6, PIN_R_DIR = 7;
const int PIN_ESTOP = 15;    // normally-closed button to GND: open = emergency
const int PIN_BATT_ADC = -1; // -1 = no divider fitted: battery is NOT reported

void slr1::hmac_sha256(const std::string &key, const std::string &msg, unsigned char out[32]) {
  mbedtls_md_hmac(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256), (const unsigned char *)key.data(), key.size(),
                  (const unsigned char *)msg.data(), msg.size(), out);
}

WebSocketsClient ws;
slr1::Guard guard;
const std::string KEY = SHARED_KEY;
long txSeq = 0;
char nonce[17];

static void sendFrame(const std::string &body) {
  std::string f = slr1::frame(KEY, body);
  ws.sendTXT(f.c_str(), f.size());
}
static std::string head(const char *type) {
  return std::string("{\"v\":1,\"type\":\"") + type + "\",\"seq\":" + std::to_string(++txSeq) + ",\"sid\":\"" + guard.sid + "\"";
}

static void drive() {
#if MOTORS_ENABLED
  digitalWrite(PIN_L_DIR, guard.left >= 0);
  digitalWrite(PIN_R_DIR, guard.right >= 0);
  analogWrite(PIN_L_PWM, abs(guard.left) * 255 / 100);
  analogWrite(PIN_R_PWM, abs(guard.right) * 255 / 100);
#else
  analogWrite(PIN_L_PWM, 0);
  analogWrite(PIN_R_PWM, 0);
#endif
}

static void onEvent(WStype_t type, uint8_t *payload, size_t len) {
  if (type == WStype_CONNECTED) {
    guard.sid.clear(); guard.last_seq = -1; guard.halt(); txSeq = 0;
    snprintf(nonce, sizeof(nonce), "%08lx%08lx", (unsigned long)esp_random(), (unsigned long)esp_random());
    sendFrame(head("hello") + ",\"device_id\":\"" DEVICE_ID "\",\"nonce\":\"" + nonce + "\"}");
  } else if (type == WStype_DISCONNECTED) {
    guard.sid.clear(); guard.halt();
  } else if (type == WStype_TEXT) {
    std::string body;
    if (!slr1::verify(KEY, std::string((char *)payload, len), body)) return;
    if (guard.sid.empty()) {
      if (slr1::jstr(body, "type") == "welcome" && slr1::jstr(body, "nonce") == nonce) {
        guard.sid = slr1::jstr(body, "session"); guard.last_rx_ms = millis();
      }
      return;
    }
    const char *reason;
    bool ok = guard.handle(body, millis(), reason);
    if (slr1::jstr(body, "type") != "heartbeat")
      sendFrame(head("ack") + ",\"ack\":" + std::to_string(slr1::jint(body, "seq", 0)) + ",\"ok\":" + (ok ? "true" : "false") +
           ",\"reason\":\"" + reason + "\"}");
  }
}

void setup() {
  pinMode(PIN_L_DIR, OUTPUT); pinMode(PIN_R_DIR, OUTPUT);
  pinMode(PIN_L_PWM, OUTPUT); pinMode(PIN_R_PWM, OUTPUT);
  pinMode(PIN_ESTOP, INPUT_PULLUP);
  drive();
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) delay(250);
  ws.begin(SERVER_HOST, SERVER_PORT, "/ws/robot");   // use beginSSL with a CA certificate for wss
  ws.onEvent(onEvent);
  ws.setReconnectInterval(2000);
}

void loop() {
  ws.loop();
  unsigned long now = millis();
  if (digitalRead(PIN_ESTOP) == HIGH) { guard.estop = true; guard.halt(); }
  guard.tick(now);
  drive();
  static unsigned long last = 0;
  if (!guard.sid.empty() && now - last >= 500) {
    last = now;
    std::string t = head("telemetry") + ",\"estop\":" + (guard.estop ? "true" : "false") + ",\"state\":\"" +
                    ((guard.left || guard.right) ? (MOTORS_ENABLED ? "moving" : "motors_disabled") : "stopped") + "\"";
    if (PIN_BATT_ADC >= 0) t += ",\"battery_mv\":" + std::to_string(analogReadMilliVolts(PIN_BATT_ADC));
    sendFrame(t + "}");
  }
}
