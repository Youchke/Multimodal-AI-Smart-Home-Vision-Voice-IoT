/*
  ESP32 HTTP IoT Server for Multimodal Project
  Adapted to serve the API expected by arduino.py
  
  Endpoints:
  - /led/on
  - /led/off
  - /door/open
  - /door/close
  - /temp
*/

#include <WiFi.h>
#include <WebServer.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <DHT.h>
#include <ESP32Servo.h>

// ===== CONFIGURATION WIFI =====
// Le mode "net.forward" de Wokwi permet de rediriger localhost:8180 -> ESP32:80
// On utilise le SSID par défaut du simulateur.
#define WIFI_SSID "Wokwi-GUEST"
#define WIFI_PASSWORD ""
#define WIFI_CHANNEL 6

// ===== CONFIG MATERIEL =====
#define LED_PIN 27
#define SERVO_PIN 15
#define DHT_PIN 4
#define DHT_TYPE DHT22

// ===== OLED CONFIG =====
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// ===== IOT OBJECTS =====
WebServer server(80);
DHT dht(DHT_PIN, DHT_TYPE);
Servo myServo;

// ===== ETAT =====
bool ledState = false;
bool doorOpen = false;

// ===== HANDLERS API (Pour Python) =====

void handleRoot() {
  server.send(200, "text/plain", "ESP32 Ready for Python Control");
}

void handleLedOn() {
  digitalWrite(LED_PIN, HIGH);
  ledState = true;
  updateOLED("LED ON");
  server.send(200, "text/plain", "LED ON");
  Serial.println(">> COMMANDE: Allumer Lumiere");
}

void handleLedOff() {
  digitalWrite(LED_PIN, LOW);
  ledState = false;
  updateOLED("LED OFF");
  server.send(200, "text/plain", "LED OFF");
  Serial.println(">> COMMANDE: Eteindre Lumiere");
}

void handleDoorOpen() {
  myServo.write(90); // 90 degrés
  doorOpen = true;
  updateOLED("PORTE OUVERTE");
  server.send(200, "text/plain", "DOOR OPEN");
  Serial.println(">> COMMANDE: Ouvrir Porte");
}

void handleDoorClose() {
  myServo.write(0); // 0 degrés
  doorOpen = false;
  updateOLED("PORTE FERMEE");
  server.send(200, "text/plain", "DOOR CLOSED");
  Serial.println(">> COMMANDE: Fermer Porte");
}

void handleTemp() {
  float t = dht.readTemperature();
  if (isnan(t)) {
    server.send(500, "text/plain", "Erreur Capteur");
    Serial.println(">> ERREUR: Lecture DHT");
  } else {
    String tempStr = String(t, 2);
    server.send(200, "text/plain", tempStr);
    updateOLED("Temp: " + tempStr + "C");
    Serial.println(">> DEMANDE: Temperature (" + tempStr + "C)");
  }
}

// ===== HELPER OLED =====
void updateOLED(String msg) {
  display.clearDisplay();
  display.setCursor(0, 0);
  display.setTextSize(1);
  display.println("Maison Intelligente");
  display.println("-------------------");
  display.setTextSize(2);
  display.setCursor(0, 25);
  display.println(msg);
  display.display();
}

// ===== SETUP & LOOP =====
void setup(void) {
  Serial.begin(115200);

  // 1. Initialisation Matériel
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  
  dht.begin();
  
  // Note: ESP32Servo attach
  myServo.attach(SERVO_PIN);
  myServo.write(0); // Fermé

  Wire.begin();
  if(!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println(F("OLED allocation failed"));
  } else {
    display.clearDisplay();
    display.setTextColor(WHITE);
    display.display();
  }
  updateOLED("BOOT...");

  // 2. Connexion WiFi
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD, WIFI_CHANNEL);
  Serial.print("Connecting to WiFi ");
  Serial.print(WIFI_SSID);
  while (WiFi.status() != WL_CONNECTED) {
    delay(100);
    Serial.print(".");
  }
  Serial.println(" Connected!");
  Serial.print("IP address: ");
  Serial.println(WiFi.localIP());

  updateOLED("WIFI OK");

  // 3. Configuration Serveur
  server.on("/", handleRoot);
  server.on("/led/on", handleLedOn);
  server.on("/led/off", handleLedOff);
  server.on("/door/open", handleDoorOpen);
  server.on("/door/close", handleDoorClose);
  server.on("/temp", handleTemp);

  server.begin();
  Serial.println("\n\n>>> NOUVEAU CODE CHARGE AVEC SUCCES !!! <<<");
  Serial.println(">>> Utiliser http://localhost:8180 <<<");
}

void loop(void) {
  server.handleClient();
  delay(2);
}
