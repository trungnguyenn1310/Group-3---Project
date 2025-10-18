#include <Adafruit_Sensor.h>
#include <DHT.h>
#include <DHT_U.h>

#define DHTPIN 7
#define DHTTYPE DHT11

#define BLUE_LED 2
#define YELLOW_LED 3
#define RED_LED 4
#define BUZZER 5

DHT dht(DHTPIN, DHTTYPE);

String inputString = "";
bool manualMode = false;

void setup() {
  Serial.begin(9600);
  dht.begin();

  pinMode(BLUE_LED, OUTPUT);
  pinMode(YELLOW_LED, OUTPUT);
  pinMode(RED_LED, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  Serial.println("System initialized. Type 'manual' or 'auto'.");
}

void loop() {
  if (Serial.available()) {
    inputString = Serial.readStringUntil('\n');
    inputString.trim();

    if (inputString.equalsIgnoreCase("manual")) {
      manualMode = true;
      Serial.println("Manual mode ON. Enter 'temperature,humidity' (e.g., 30,60):");
      return;
    } else if (inputString.equalsIgnoreCase("auto")) {
      manualMode = false;
      Serial.println("Auto mode ON.");
      return;
    }

    if (manualMode) {
      int commaIndex = inputString.indexOf(',');
      if (commaIndex != -1) {
        float temp = inputString.substring(0, commaIndex).toFloat();
        float hum = inputString.substring(commaIndex + 1).toFloat();
        handleSensorData(temp, hum);
      } else {
        Serial.println("Invalid format! Use: 30,60");
      }
      return;
    }
  }

  if (!manualMode) {
    float humidity = dht.readHumidity();
    float temperature = dht.readTemperature();

    if (isnan(humidity) || isnan(temperature)) {
      Serial.println("Error: Failed to read from DHT sensor.");
      return;
    }

    handleSensorData(temperature, humidity);
  }

  delay(2000);
}

void handleSensorData(float temp, float hum) {
  int buzzerState = 0;

  digitalWrite(BLUE_LED, LOW);
  digitalWrite(YELLOW_LED, LOW);
  digitalWrite(RED_LED, LOW);
  digitalWrite(BUZZER, LOW);

  if (temp > 35 || temp < 5 || hum > 80 || hum < 30) {
    digitalWrite(RED_LED, HIGH);
    buzzerState = 1;
    beep();
  } else if (temp > 30 || hum > 70) {
    digitalWrite(YELLOW_LED, HIGH);
    buzzerState = 1;
    beep();
  } else {
    digitalWrite(BLUE_LED, HIGH);
  }


  Serial.print("<temperature=");
  Serial.print(temp);
  Serial.print(",humidity=");
  Serial.print(hum);
  Serial.print(",blue_led=");
  Serial.print(digitalRead(BLUE_LED));
  Serial.print(",yellow_led=");
  Serial.print(digitalRead(YELLOW_LED));
  Serial.print(",red_led=");
  Serial.print(digitalRead(RED_LED));
  Serial.print(",buzzer=");
  Serial.print(buzzerState);  
  Serial.println(">");
}
void beep() {
  digitalWrite(BUZZER, HIGH);
  delay(200); 
  digitalWrite(BUZZER, LOW);
}