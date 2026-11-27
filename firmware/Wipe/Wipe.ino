/*
 * TrueSignal Wipe: se încarcă pe placă înainte să predai kitul.
 *
 * Bootloader-ul Arduino rescrie doar paginile de flash pe care le ocupă sketch-ul nou.
 * Un sketch gol ar lăsa restul flash-ului vechi (cu cheia HMAC) neatins. De aceea sketch-ul
 * acesta umple aproape tot flash-ul aplicației (32 256 de octeți pe Uno) cu zerouri.
 * Șterge și EEPROM-ul (contorul TrueSignal).
 *
 * După încărcare, Serial Monitor (9600) trebuie să arate „Wipe gata”.
 * Arduino IDE trebuie să raporteze peste 31 000 de octeți folosiți. Dacă raportează mai puțin, mărește FILL_BYTES.
 */
#include <EEPROM.h>
#include <avr/pgmspace.h>

#define FILL_BYTES 29696

const uint8_t filler[FILL_BYTES] PROGMEM = { 0 };

void setup() {
  Serial.begin(9600);
  // Citim din filler ca linkerul să nu-l elimine.
  volatile uint8_t sink = 0;
  for (uint16_t i = 0; i < FILL_BYTES; i += 512) sink ^= pgm_read_byte(&filler[i]);
  for (uint16_t i = 0; i < EEPROM.length(); i++) {
    if (EEPROM.read(i) != 0xFF) EEPROM.write(i, 0xFF);
  }
  Serial.print(F("Wipe gata. Flash umplut: "));
  Serial.print(FILL_BYTES);
  Serial.print(F(" octeti, EEPROM sters. Control: "));
  Serial.println(sink);
}

void loop() {}
