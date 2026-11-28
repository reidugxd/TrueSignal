/*
 * TrueSignal: telemetrie semnată prin Kineis.
 * Pornit din exemplul organizatorilor (Cassini_Example_Sketch v0.5.9, Verhaert x AllThingsTalk x Kineis).
 *
 * Schimbări față de exemplu:
 *  - lumina și sunetul: valoarea brută e ținută în int și rezultatul e limitat la 0-255 (exemplul o trunchia în byte);
 *  - payload de 23 de octeți semnat cu HMAC-SHA256 (vezi ts_payload.h), cu contor păstrat în EEPROM;
 *  - tipărește mereu „TS payload: <hex>” pe serial, ca decodorul să poată fi testat pe USB fără satelit.
 *
 * Înainte de compilare:
 *  - firmware/get_kim_library.sh aduce KIM_Arduino_Library.cpp/.h din repo-ul organizatorilor;
 *  - python3 bridge/make_key.py creează secrets.h (nu intră în git; cheia stă în flash, PROGMEM);
 *  - înainte să predai kitul: încarcă firmware/Wipe/Wipe.ino (vezi firmware/README.md).
 *  - bibliotecile Arduino: „Grove Temperature And Humidity Sensor” și „Grove - Barometer Sensor BMP280” (Seeed Studio).
 * Nu folosi pinul 4: pornește și oprește KIM1.
 */

#include <Wire.h>
#include <EEPROM.h>
#include "KIM_Arduino_Library.h"
#include <Grove_Temperature_And_Humidity_Sensor.h>
#include <Seeed_BMP280.h>
#include "ts_payload.h"
#include "secrets.h"

// Pune 1 dacă kitul are DHT11 în loc de DHT20. Atenție: DHT11 e pe D3, iar D3 e și trezirea KIM1.
#define TS_USE_DHT11 0

#define BUZZER_PIN         5
#define BUTTON_PIN         6
#define POTENTIOMETER_PIN  A0
#define SOUND_SENSOR_PIN   A2
#define LIGHT_SENSOR_PIN   A6

// Contorul în EEPROM: semnătură, apoi valoarea. Fără semnătură (placă nouă) pornește de la 0.
#define TS_EEPROM_ADDR  0
#define TS_EEPROM_MAGIC 0x31475354UL  // "TSG1"

char ID[2]   = "ID";
char FW[2]   = "FW";
char TX[2]   = "TX";
char PWR[3]  = "PWR";
char AFMT[4] = "AFMT";
char SAVE[8] = "SAVE_CFG";

const long    kineisTransmissionInterval = 60;  // secunde
unsigned long kineisLastTransmissionTime = 0;
const long    buttonPressIntervalLimit   = 5;   // secunde
unsigned long lastButtonPressTime        = 0;
bool          bmp280initialized          = false;
bool          kim1initialized            = false;

struct CounterRecord {
  uint32_t magic;
  uint32_t counter;
};

SoftwareSerial kimSerial(RX_KIM, TX_KIM);
KIM kineis(&kimSerial);
BMP280 bmp280;
#if TS_USE_DHT11
DHT dht(3, DHT11);
#else
DHT dht(DHT20);
#endif

uint32_t loadCounter() {
  CounterRecord rec;
  EEPROM.get(TS_EEPROM_ADDR, rec);
  if (rec.magic != TS_EEPROM_MAGIC) return 0;
  return rec.counter;
}

// Contorul se scrie înainte de trimitere, ca un mesaj să nu fie refolosit după o repornire.
uint32_t nextCounter() {
  CounterRecord rec;
  rec.magic = TS_EEPROM_MAGIC;
  rec.counter = loadCounter() + 1;
  EEPROM.put(TS_EEPROM_ADDR, rec);
  return rec.counter;
}

uint8_t readLightSensor() {
  int raw = analogRead(LIGHT_SENSOR_PIN);
  return (uint8_t)constrain(map(raw, 0, 300, 0, 255), 0, 255);
}

uint8_t readSoundSensor() {
  long value = 0;
  for (int i = 0; i < 32; i++) {
    value += analogRead(SOUND_SENSOR_PIN);
  }
  value >>= 5;
  return (uint8_t)constrain(map(value, 0, 400, 0, 255), 0, 255);
}

uint8_t readPotentiometer() {
  int raw = analogRead(POTENTIOMETER_PIN);
  return (uint8_t)constrain(map(raw, 0, 1023, 255, 0), 0, 255);
}

void buzzerBeep(int duration) {
  for (int i = 0; i < duration / 4; i++) {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(2);
    digitalWrite(BUZZER_PIN, LOW);
    delay(2);
  }
}

bool readButton() {
  return digitalRead(BUTTON_PIN) == HIGH;
}

void readAndSendData() {
  Serial.println(F("System - Reading sensor data..."));
  float temperatureRaw = dht.readTemperature();
  float humidityRaw = dht.readHumidity();
  ts_measurements m;
  // Senzor care nu răspunde: NaN. Trimitem santinela, nu o valoare inventată.
  m.temperature_c100 = (isnan(temperatureRaw) || temperatureRaw < -300.0 || temperatureRaw > 300.0)
                       ? TS_MISSING_I16 : (int16_t)(temperatureRaw * 100);
  m.humidity = (isnan(humidityRaw) || humidityRaw < 0.0 || humidityRaw > 100.0)
               ? TS_MISSING_I16 : (int16_t)humidityRaw;
  m.pressure_mbar = bmp280initialized ? (int16_t)(bmp280.getPressure() / 100) : 0;
  m.light = readLightSensor();
  m.sound = readSoundSensor();
  m.potentiometer = readPotentiometer();

  Serial.print(F("Temperature: ")); Serial.println(temperatureRaw);
  Serial.print(F("Humidity: "));    Serial.println(m.humidity);
  Serial.print(F("Pressure: "));    Serial.println(m.pressure_mbar);
  Serial.print(F("Light: "));       Serial.println(m.light);
  Serial.print(F("Sound: "));       Serial.println(m.sound);
  Serial.print(F("Potentiometer: ")); Serial.println(m.potentiometer);

  uint32_t counter = nextCounter();
  uint8_t payload[TS_PAYLOAD_LEN];
  char hexPayload[TS_PAYLOAD_LEN * 2 + 1];
  // Placa nu are receptor GNSS, deci starea OSNMA e mereu „necunoscută”.
  // Cheia stă în flash (PROGMEM). O copiem în RAM doar cât durează semnarea, apoi o ștergem.
  uint8_t key[sizeof(TS_HMAC_KEY)];
  memcpy_P(key, TS_HMAC_KEY, sizeof(key));
  ts_build_payload(payload, &m, counter, TS_OSNMA_UNKNOWN, key, sizeof(key));
  volatile uint8_t *wipe = key;  // volatile: compilatorul nu poate sări peste ștergere
  for (uint8_t i = 0; i < sizeof(key); i++) wipe[i] = 0;
  ts_to_hex(payload, hexPayload);

  Serial.print(F("Counter: ")); Serial.println(counter);
  Serial.print(F("TS payload: ")); Serial.println(hexPayload);

  if (kim1initialized) {
    Serial.println(F("Kineis - Powering on KIM1 and sending..."));
    kineis.KIM_powerON(true);
    delay(200);
    // KIM1 intră în repaus: îl trezim și verificăm că răspunde (PING) înainte de TX.
    bool ready = false;
    for (uint8_t attempt = 0; attempt < 5 && !ready; attempt++) {
      ready = kineis.KIM_check();
      if (!ready) delay(300);
    }
    Serial.print(F("Kineis - ping before TX: ")); Serial.println(ready ? F("ok") : F("no answer"));
    char *reply = kineis.KIM_sendATCommandSet(TX, sizeof(TX), hexPayload, TS_PAYLOAD_LEN * 2);
    delay(1000);
    retStatusKIM_t st = kineis.KIM_getState();
    // Diagnostic: 0 = OK, 1 = eroare de la KIM1, 2 = timp expirat (confirmarea de transmisie n-a venit)
    Serial.print(F("Kineis - TX state: ")); Serial.print((int)st);
    Serial.print(F(", reply: ")); Serial.println(reply);
    if (st == KIM_OK) {
      Serial.println(F("Kineis - Payload sent!"));
    } else {
      Serial.println(F("Kineis - Error!"));
      buzzerBeep(200);
    }
    kineis.KIM_powerON(false);
  } else {
    Serial.println(F("Kineis - KIM1 not initialized, payload not sent."));
  }
}

void initPeripherals() {
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(BUTTON_PIN, INPUT);
  pinMode(POTENTIOMETER_PIN, INPUT);
  pinMode(LIGHT_SENSOR_PIN, INPUT);
  pinMode(SOUND_SENSOR_PIN, INPUT);
  Wire.begin();
  // Kiturile noi (după oct. 2025) pot avea SPA06-003 (ID 0x11) în loc de BMP280 (ID 0x58).
  // Biblioteca Seeed 1.0.1 refuză alt ID decât 0x58, deci presiunea rămâne 0. Afișăm ID-ul pentru diagnostic.
  Wire.beginTransmission(0x77);
  Wire.write(0xD0);
  uint8_t chipId = 0;
  if (Wire.endTransmission() == 0 && Wire.requestFrom(0x77, 1) == 1) chipId = Wire.read();
  Serial.print(F("Pressure chip ID: 0x")); Serial.print(chipId, HEX);
  Serial.println(chipId == 0x58 ? F(" (BMP280)") : chipId == 0x11 ? F(" (SPA06, presiunea va fi 0)") : F(" (necunoscut)"));
  if (!bmp280.init()) {
    Serial.println(F("BMP280 - Failed to initialize sensor"));
    bmp280initialized = false;
  } else {
    Serial.println(F("BMP280 - Sensor initialized!"));
    bmp280initialized = true;
  }
  dht.begin();
}

bool initKineis() {
  Serial.println(F("Kineis - Powering up KIM1..."));
  kineis.KIM_powerON(true);
  kineis.KIM_userWakeupPinToggle();
  if (!kineis.KIM_check()) {
    Serial.println(F("Kineis - Power up failed. Booting without KIM1."));
    kim1initialized = false;
    buzzerBeep(1000);
    delay(500);
    buzzerBeep(1000);
    return false;
  }
  Serial.print(F("Kineis - Module ID: "));
  Serial.println(kineis.KIM_sendATCommandGet(ID, sizeof(ID)));
  Serial.print(F("Kineis - Module Firmware: "));
  Serial.println(kineis.KIM_sendATCommandGet(FW, sizeof(FW)));
  kineis.KIM_sendATCommandSet(AFMT, sizeof(AFMT), "1,16,32", sizeof("1,16,32"));
  kineis.KIM_sendATCommandSet(PWR, sizeof(PWR), "1000", sizeof("1000") - 1);
  kineis.KIM_sendATCommandSet(SAVE, sizeof(SAVE), "", sizeof(""));
  kim1initialized = true;
  return true;
}

void setup() {
  Serial.begin(9600);
  delay(200);
  Serial.println(F("System - Booting TrueSignal..."));
  Serial.print(F("Counter in EEPROM: ")); Serial.println(loadCounter());
  initPeripherals();
  initKineis();
  Serial.println(F("System - Ready."));
}

void loop() {
  if (millis() - kineisLastTransmissionTime >= (unsigned long)kineisTransmissionInterval * 1000UL) {
    readAndSendData();
    kineisLastTransmissionTime = millis();
  }
  if (readButton() && millis() - lastButtonPressTime >= (unsigned long)buttonPressIntervalLimit * 1000UL) {
    Serial.println(F("Button - Pressed"));
    buzzerBeep(50);
    readAndSendData();
    kineisLastTransmissionTime = millis();
    lastButtonPressTime = millis();
  }
}
