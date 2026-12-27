#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <lwip/sockets.h>
#include "fixture.h"

// Isolated transport test only. This image performs no SWD or target UART I/O.
WiFiServer telemetry(19021);
WebServer http(80);
WiFiClient viewer;
uint32_t sent = 0, dropped = 0;
unsigned long nextSend = 0;

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_AP);
  String suffix = WiFi.softAPmacAddress();
  suffix.replace(":", "");
  String ssid = "WirelessDebug-TEST-" + suffix.substring(6);
  WiFi.softAP(ssid.c_str(), "33013401");
  telemetry.begin();
  telemetry.setNoDelay(true);
  http.on("/status", [] {
    String body = "{\"mode\":\"MOCK_TRANSPORT_ONLY\",\"target_attached\":false,"
      "\"gdb_supported\":false,\"rtt_capture_supported\":false,\"raw_test_port\":19021,"
      "\"sent\":" + String(sent) + ",\"dropped\":" + String(dropped) +
      ",\"uptime_ms\":" + String(millis()) + "}";
    http.send(200, "application/json", body);
  });
  http.begin();
  Serial.printf("MOCK ONLY SSID=%s IP=%s raw=19021 status=/status\n",
    ssid.c_str(), WiFi.softAPIP().toString().c_str());
}

void loop() {
  http.handleClient();
  if (telemetry.hasClient()) {
    WiFiClient incoming = telemetry.available();
    if (viewer && viewer.connected()) incoming.stop();
    else { viewer = incoming; }
  }
  if (viewer && viewer.connected()) {
    for (unsigned budget=0; budget<256 && viewer.available(); ++budget) viewer.read();
    if ((int32_t)(millis() - nextSend) >= 0) {
      nextSend = millis() + 100;
      size_t n = strlen(TEST_RECORD);
      int result = send(viewer.fd(), TEST_RECORD, n, MSG_DONTWAIT);
      if (result == (int)n) ++sent;
      else { ++dropped; viewer.stop(); }
    }
  }
  delay(1);
}
