/* Rulează codul de pe placă pe Mac și tipărește rezultate pe care testul Python le compară. */
#include <stdio.h>
#include <string.h>
#include "../TrueSignal/ts_payload.h"

static void print_hex(const char *label, const uint8_t *p, size_t n) {
    size_t i;
    printf("%s ", label);
    for (i = 0; i < n; i++) printf("%02x", p[i]);
    printf("\n");
}

int main(void) {
    uint8_t mac[32];
    uint8_t long_key[131];
    uint8_t key[32];
    uint8_t payload[TS_PAYLOAD_LEN];
    char hex[TS_PAYLOAD_LEN * 2 + 1];
    size_t i;
    const char *msg6 = "Test Using Larger Than Block-Size Key - Hash Key First";
    ts_measurements m;

    /* RFC 4231, cazul 2 */
    ts_hmac_sha256((const uint8_t *)"Jefe", 4,
                   (const uint8_t *)"what do ya want for nothing?", 28, mac);
    print_hex("rfc4231_2", mac, 32);

    /* RFC 4231, cazul 6 (cheie mai lungă decât blocul) */
    memset(long_key, 0xaa, sizeof(long_key));
    ts_hmac_sha256(long_key, sizeof(long_key), (const uint8_t *)msg6, strlen(msg6), mac);
    print_hex("rfc4231_6", mac, 32);

    /* Payload-uri cu cheia 00 01 02 ... 1f */
    for (i = 0; i < sizeof(key); i++) key[i] = (uint8_t)i;
    m.temperature_c100 = 2150; m.humidity = 45; m.pressure_mbar = 1013;
    m.light = 200; m.sound = 30; m.potentiometer = 128;
    ts_build_payload(payload, &m, 42UL, TS_OSNMA_UNKNOWN, key, sizeof(key));
    ts_to_hex(payload, hex);
    printf("payload_a %s\n", hex);

    m.temperature_c100 = -575; m.humidity = 99; m.pressure_mbar = 980;
    m.light = 0; m.sound = 255; m.potentiometer = 1;
    ts_build_payload(payload, &m, 4000000000UL, TS_OSNMA_FAIL, key, sizeof(key));
    ts_to_hex(payload, hex);
    printf("payload_b %s\n", hex);

    m.temperature_c100 = TS_MISSING_I16; m.humidity = TS_MISSING_I16; m.pressure_mbar = 0;
    m.light = 7; m.sound = 8; m.potentiometer = 9;
    ts_build_payload(payload, &m, 1UL, TS_OSNMA_UNKNOWN, key, sizeof(key));
    ts_to_hex(payload, hex);
    printf("payload_c %s\n", hex);
    return 0;
}
