// Host build of the firmware protocol core (OpenSSL HMAC instead of mbedTLS).
// Reads frames on stdin: "<millis> <frame>"; prints the guard decision for each.
#include <openssl/evp.h>
#include <openssl/hmac.h>
#include <iostream>
#include "protocol.h"

void slr1::hmac_sha256(const std::string &key, const std::string &msg, unsigned char out[32]) {
  unsigned int n = 32;
  HMAC(EVP_sha256(), key.data(), (int)key.size(), (const unsigned char *)msg.data(), msg.size(), out, &n);
}

int main(int argc, char **argv) {
  slr1::Guard g;
  std::string key = argv[1];
  g.sid = argv[2];
  unsigned long now;
  while (std::cin >> now) {
    std::string f, body;
    std::getline(std::cin >> std::ws, f);
    const char *reason = "signature";
    bool ok = false;
    if (f == "TICK") { g.tick(now); ok = true; reason = ""; }
    else if (slr1::verify(key, f, body)) { g.tick(now); ok = g.handle(body, now, reason); }
    std::cout << ok << " " << (*reason ? reason : "-") << " " << g.left << " " << g.right << " " << g.estop << "\n";
  }
  std::cout << slr1::frame(key, "{\"v\":1,\"type\":\"ack\",\"seq\":1,\"sid\":\"s1\",\"ack\":7,\"ok\":true}") << "\n";
}
