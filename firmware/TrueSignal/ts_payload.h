/*
 * TrueSignal: payload Kineis semnat (23 de octeți) și HMAC-SHA256.
 * C pur, fără Arduino: același cod se compilează pe placă și pe Mac (teste).
 *
 * Format (little endian):
 *   0-1   temperatură int16, °C * 100 (TS_MISSING_I16 = lipsă)
 *   2-3   umiditate int16, % (TS_MISSING_I16 = lipsă)
 *   4-5   presiune int16, mbar
 *   6     lumină 0-255
 *   7     sunet 0-255
 *   8     potențiometru 0-255
 *   9-12  contor uint32
 *   13-20 HMAC-SHA256 trunchiat la 8 octeți, peste octeții 0-12 și 21-22
 *   21    stare OSNMA: 0 necunoscută, 1 ok, 2 eșec
 *   22    versiunea formatului
 * Octeții 0-8 sunt identici cu exemplul organizatorilor, deci ABCL-ul lor merge în continuare.
 */
#ifndef TS_PAYLOAD_H
#define TS_PAYLOAD_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

#define TS_PAYLOAD_LEN   23
#define TS_MAC_LEN       8
#define TS_VERSION       1
#define TS_MISSING_I16   INT16_MIN  /* senzorul nu a răspuns */

#define TS_OSNMA_UNKNOWN 0
#define TS_OSNMA_OK      1
#define TS_OSNMA_FAIL    2

typedef struct {
    int16_t  temperature_c100;
    int16_t  humidity;
    int16_t  pressure_mbar;
    uint8_t  light;
    uint8_t  sound;
    uint8_t  potentiometer;
} ts_measurements;

/* Rezultatul complet HMAC-SHA256 (32 de octeți). */
void ts_hmac_sha256(const uint8_t *key, size_t key_len,
                    const uint8_t *msg, size_t msg_len,
                    uint8_t out[32]);

/* Construiește payload-ul semnat. */
void ts_build_payload(uint8_t out[TS_PAYLOAD_LEN],
                      const ts_measurements *m,
                      uint32_t counter,
                      uint8_t osnma_status,
                      const uint8_t *key, size_t key_len);

/* Payload-ul ca text hex, cu majuscule și terminat cu '\0' (47 de caractere). */
void ts_to_hex(const uint8_t in[TS_PAYLOAD_LEN], char out[TS_PAYLOAD_LEN * 2 + 1]);

#ifdef __cplusplus
}
#endif

#endif
