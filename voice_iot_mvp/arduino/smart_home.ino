#include <Servo.h>
#include <DHT.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_GFX.h>

#define LED_PIN 2
#define SERVO_PIN 3
#define DHT_PIN 4
#define DHTTYPE DHT11

Servo doorServo;
DHT dht(DHT_PIN, DHTTYPE);

Adafruit_SSD1306 display(128, 64, &Wire, -1);

void setup() {
  Serial.begin(9600);

  pinMode(LED_PIN, OUTPUT);
  doorServo.attach(SERVO_PIN);
  dht.begin();

  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();
  display.display();

  doorServo.write(0); // porte fermée
}

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "LED_ON") {
      digitalWrite(LED_PIN, HIGH);
    }
    else if (cmd == "LED_OFF") {
      digitalWrite(LED_PIN, LOW);
    }
    else if (cmd == "DOOR_OPEN") {
      doorServo.write(90);
    }
    else if (cmd == "DOOR_CLOSE") {
      doorServo.write(0);
    }
    else if (cmd == "GET_TEMP") {
      float temp = dht.readTemperature();

      display.clearDisplay();
      display.setTextSize(2);
      display.setTextColor(WHITE);
      display.setCursor(0, 20);
      display.print("Temp: ");
      display.print(temp);
      display.print(" C");
      display.display();
    }
  }
}
