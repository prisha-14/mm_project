// 1️⃣ Define your template info FIRST
#define BLYNK_TEMPLATE_ID   "TMPL3SiVoDHPH"
#define BLYNK_TEMPLATE_NAME "gps alerts"
#define BLYNK_AUTH_TOKEN    "yyRjsw6VNgcWDXbzNJ6wI0yZUTysCU87"

// 2️⃣ Then include libraries
#include <TinyGPSPlus.h>
#include <HardwareSerial.h>
#include <WiFi.h>
#include <BlynkSimpleEsp32.h>
#include <Wire.h>
#include <RTClib.h>   // RTC library

char ssid[] = "Azad Galaxy";
char pass[] = "ddny4339";

#define EVENT_ID "buttonpressed"  // Event key in Blynk console

#define BLYNK_PRINT Serial

// ---------------------- GPS Setup ----------------------
TinyGPSPlus gps;
HardwareSerial gpsSerial(2);
#define GPS_RX 16
#define GPS_TX 17

// ---------------------- RTC Setup ----------------------
RTC_DS3231 rtc;

// ---------------------- Button Setup -------------------
#define BUTTON_PIN 15
int lastButtonState = HIGH;
unsigned long lastDebounceTime = 0;
#define DEBOUNCE_MS 50
bool alertSent = false;

// ---------------------- Setup --------------------------
void setup() {
  Serial.begin(115200);

  pinMode(BUTTON_PIN, INPUT_PULLUP);
  gpsSerial.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);

  Blynk.begin(BLYNK_AUTH_TOKEN, ssid, pass);

  // Initialize RTC
  if (!rtc.begin()) {
    Serial.println("Couldn't find RTC");
    while (1);
  }
  // rtc.adjust(DateTime(F(_DATE), F(TIME_))); // Uncomment once to set RTC to current time

  Serial.println("Waiting for GPS fix...");
}

// ---------------------- Loop ---------------------------
void loop() {
  Blynk.run();

  // Read GPS data
  while (gpsSerial.available() > 0) {
    gps.encode(gpsSerial.read());
  }

  // Button debounce logic
  int reading = digitalRead(BUTTON_PIN);
  if (reading != lastButtonState) lastDebounceTime = millis();

  if ((millis() - lastDebounceTime) > DEBOUNCE_MS) {
    if (reading == LOW && !alertSent) {
      sendGPSLocation();
      alertSent = true;
    }
    if (reading == HIGH) alertSent = false;
  }

  lastButtonState = reading;
}

// ---------------------- Send GPS data ------------------
void sendGPSLocation() {
  if (gps.location.isValid()) {
    String lat = String(gps.location.lat(), 6);
    String lon = String(gps.location.lng(), 6);
    String mapsLink = "https://www.google.com/maps?q=" + lat + "," + lon;

    // Read time from RTC
    DateTime now = rtc.now();

    // Format time with leading zeros
    String currentTime = "";
    if (now.hour() < 10) currentTime += "0";
    currentTime += String(now.hour()) + ":";
    if (now.minute() < 10) currentTime += "0";
    currentTime += String(now.minute()) + ":";
    if (now.second() < 10) currentTime += "0";
    currentTime += String(now.second());

    String message = "Button Pressed!\nCurrent Location:\n" + mapsLink + "\nTime (IST): " + currentTime;

    Blynk.logEvent(EVENT_ID, message);  // send push notification
    Serial.println(message);             // also print on Serial Monitor
  } else {
    String notReady = "GPS not ready yet. Wait for satellite fix!";
    Blynk.logEvent(EVENT_ID, notReady);
    Serial.println(notReady);
  }
}