// SL-R1 wire protocol v1 - portable core (ESP32 and host tests).
// Frame: <64 hex HMAC-SHA256>|<compact JSON>. Mirror of backend/app/robot/protocol.py
#pragma once
#include <string>
#include <cstdlib>
#include <cstring>

namespace slr1 {
// Provided by the platform: writes the 32-byte HMAC-SHA256 of msg into out.
void hmac_sha256(const std::string &key, const std::string &msg, unsigned char out[32]);

inline std::string sign(const std::string &key, const std::string &body) {
  unsigned char mac[32];
  hmac_sha256(key, body, mac);
  static const char *H = "0123456789abcdef";
  std::string hex;
  for (int i = 0; i < 32; i++) { hex += H[mac[i] >> 4]; hex += H[mac[i] & 15]; }
  return hex;
}

inline std::string frame(const std::string &key, const std::string &body) { return sign(key, body) + "|" + body; }

// Constant-time signature check; body receives the JSON on success.
inline bool verify(const std::string &key, const std::string &f, std::string &body) {
  if (f.size() < 66 || f.size() > 768 || f[64] != '|') return false;
  std::string b = f.substr(65), good = sign(key, b);
  unsigned char diff = 0;
  for (int i = 0; i < 64; i++) diff |= (unsigned char)(f[i] ^ good[i]);
  if (diff) return false;
  body = b;
  return true;
}

// Minimal readers for the flat JSON produced by the server (no nesting, no escaped quotes).
inline std::string jstr(const std::string &j, const char *k) {
  std::string key = std::string("\"") + k + "\":\"";
  size_t p = j.find(key);
  if (p == std::string::npos) return "";
  p += key.size();
  size_t e = j.find('"', p);
  return e == std::string::npos ? "" : j.substr(p, e - p);
}
inline long jint(const std::string &j, const char *k, long dflt) {
  std::string key = std::string("\"") + k + "\":";
  size_t p = j.find(key);
  if (p == std::string::npos) return dflt;
  return std::strtol(j.c_str() + p + key.size(), nullptr, 10);
}

// Safety state machine: fail-safe on anything unexpected.
struct Guard {
  std::string sid;
  long last_seq = -1;
  unsigned long last_rx_ms = 0;
  unsigned long move_until_ms = 0;
  bool estop = false;
  int left = 0, right = 0;

  void halt() { left = right = 0; move_until_ms = 0; }

  // Returns true when the command was accepted. reason is set otherwise.
  bool handle(const std::string &body, unsigned long now, const char *&reason) {
    reason = "";
    long seq = jint(body, "seq", -1);
    if (jint(body, "v", 0) != 1 || sid.empty() || jstr(body, "sid") != sid) { reason = "session"; return false; }
    if (seq <= last_seq) { reason = "replay"; return false; }
    last_seq = seq;
    last_rx_ms = now;
    std::string t = jstr(body, "type");
    if (t == "heartbeat") return true;
    if (t == "stop") { halt(); return true; }
    if (t == "estop") { estop = true; halt(); return true; }
    if (t == "estop_reset") { estop = false; halt(); return true; }
    if (t == "move") {
      if (estop) { reason = "estop"; return false; }
      long l = jint(body, "left", 0), r = jint(body, "right", 0), ms = jint(body, "ms", 0);
      if (l < -40 || l > 40 || r < -40 || r > 40 || ms < 50 || ms > 1000) { reason = "range"; return false; }
      left = (int)l; right = (int)r; move_until_ms = now + (unsigned long)ms;
      return true;
    }
    reason = "type";
    return false;
  }

  // Call often: stops on command expiry, lost heartbeat or emergency stop.
  void tick(unsigned long now) {
    if (estop || (move_until_ms && (long)(now - move_until_ms) >= 0) || (now - last_rx_ms) > 1000) halt();
  }
};
}  // namespace slr1
