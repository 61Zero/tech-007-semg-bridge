#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>

const char* ssid     = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";
const char* udpAddress = "192.168.1.100";
const int udpPort = 4210;

WiFiUDP udp;

const int numChannels = 4;
const int adcPins[numChannels] = {1, 2, 3, 4};
const unsigned long sampleIntervalUs = 1000;
const int BATCH = 10;
const int MAX_PACKET = 1024;

unsigned long lastSampleTime = 0;
uint32_t sampleIndex = 0;
char packetBuffer[MAX_PACKET];
int packetLen = 0;

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  for (int i = 0; i < numChannels; i++) {
    pinMode(adcPins[i], INPUT);
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
  }
  Serial.print("IP: ");
  Serial.println(WiFi.localIP());
  udp.begin(udpPort);
}

void loop() {
  unsigned long now = micros();
  if ((unsigned long)(now - lastSampleTime) >= sampleIntervalUs) {
    lastSampleTime += sampleIntervalUs;

    int ch0 = analogRead(adcPins[0]);
    int ch1 = analogRead(adcPins[1]);
    int ch2 = analogRead(adcPins[2]);
    int ch3 = analogRead(adcPins[3]);

    int n = snprintf(packetBuffer + packetLen, MAX_PACKET - packetLen,
                     "%lu,%lu,%d,%d,%d,%d\n",
                     (unsigned long)sampleIndex, (unsigned long)now,
                     ch0, ch1, ch2, ch3);
    if (n > 0 && packetLen + n < MAX_PACKET) {
      packetLen += n;
    } else {
      if (n < 0) Serial.println("ERR: snprintf formatting failed");
      packetLen = 0;
    }
    sampleIndex++;

    if (sampleIndex % BATCH == 0 && packetLen > 0) {
      udp.beginPacket(udpAddress, udpPort);
      udp.write((uint8_t*)packetBuffer, packetLen);
      udp.endPacket();
      packetLen = 0;
    }
  }
}
