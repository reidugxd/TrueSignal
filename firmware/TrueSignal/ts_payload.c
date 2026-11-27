/*
 * SHA-256 compact (FIPS 180-4) și HMAC (RFC 2104) pentru ATmega328P (2 KB RAM).
 * Programul de mesaj folosește doar 16 cuvinte (64 de octeți), iar constantele stau în flash pe AVR.
 */
#include "ts_payload.h"
#include <string.h>

#ifdef __AVR__
#include <avr/pgmspace.h>
#define K_READ(i) pgm_read_dword(&K[i])
#define K_ATTR PROGMEM
#else
#define K_READ(i) (K[i])
#define K_ATTR
#endif

static const uint32_t K[64] K_ATTR = {
    0x428a2f98UL, 0x71374491UL, 0xb5c0fbcfUL, 0xe9b5dba5UL, 0x3956c25bUL, 0x59f111f1UL, 0x923f82a4UL, 0xab1c5ed5UL,
    0xd807aa98UL, 0x12835b01UL, 0x243185beUL, 0x550c7dc3UL, 0x72be5d74UL, 0x80deb1feUL, 0x9bdc06a7UL, 0xc19bf174UL,
    0xe49b69c1UL, 0xefbe4786UL, 0x0fc19dc6UL, 0x240ca1ccUL, 0x2de92c6fUL, 0x4a7484aaUL, 0x5cb0a9dcUL, 0x76f988daUL,
    0x983e5152UL, 0xa831c66dUL, 0xb00327c8UL, 0xbf597fc7UL, 0xc6e00bf3UL, 0xd5a79147UL, 0x06ca6351UL, 0x14292967UL,
    0x27b70a85UL, 0x2e1b2138UL, 0x4d2c6dfcUL, 0x53380d13UL, 0x650a7354UL, 0x766a0abbUL, 0x81c2c92eUL, 0x92722c85UL,
    0xa2bfe8a1UL, 0xa81a664bUL, 0xc24b8b70UL, 0xc76c51a3UL, 0xd192e819UL, 0xd6990624UL, 0xf40e3585UL, 0x106aa070UL,
    0x19a4c116UL, 0x1e376c08UL, 0x2748774cUL, 0x34b0bcb5UL, 0x391c0cb3UL, 0x4ed8aa4aUL, 0x5b9cca4fUL, 0x682e6ff3UL,
    0x748f82eeUL, 0x78a5636fUL, 0x84c87814UL, 0x8cc70208UL, 0x90befffaUL, 0xa4506cebUL, 0xbef9a3f7UL, 0xc67178f2UL
};

typedef struct {
    uint32_t h[8];
    uint8_t  buf[64];
    uint32_t total;   /* octeți procesați; ajunge pentru mesajele noastre */
    uint8_t  used;
} sha256_ctx;

#define ROTR(x, n) (((x) >> (n)) | ((x) << (32 - (n))))

static void sha256_block(sha256_ctx *c) {
    uint32_t w[16];
    uint32_t a, b, cc, d, e, f, g, h, t1, t2, s0, s1;
    uint8_t i;
    for (i = 0; i < 16; i++) {
        w[i] = ((uint32_t)c->buf[i * 4] << 24) | ((uint32_t)c->buf[i * 4 + 1] << 16) |
               ((uint32_t)c->buf[i * 4 + 2] << 8) | (uint32_t)c->buf[i * 4 + 3];
    }
    a = c->h[0]; b = c->h[1]; cc = c->h[2]; d = c->h[3];
    e = c->h[4]; f = c->h[5]; g = c->h[6]; h = c->h[7];
    for (i = 0; i < 64; i++) {
        uint32_t wi;
        if (i < 16) {
            wi = w[i];
        } else {
            uint32_t w15 = w[(i + 1) & 15], w2 = w[(i + 14) & 15];
            s0 = ROTR(w15, 7) ^ ROTR(w15, 18) ^ (w15 >> 3);
            s1 = ROTR(w2, 17) ^ ROTR(w2, 19) ^ (w2 >> 10);
            wi = w[i & 15] = w[i & 15] + s0 + w[(i + 9) & 15] + s1;
        }
        t1 = h + (ROTR(e, 6) ^ ROTR(e, 11) ^ ROTR(e, 25)) + ((e & f) ^ (~e & g)) + K_READ(i) + wi;
        t2 = (ROTR(a, 2) ^ ROTR(a, 13) ^ ROTR(a, 22)) + ((a & b) ^ (a & cc) ^ (b & cc));
        h = g; g = f; f = e; e = d + t1;
        d = cc; cc = b; b = a; a = t1 + t2;
    }
    c->h[0] += a; c->h[1] += b; c->h[2] += cc; c->h[3] += d;
    c->h[4] += e; c->h[5] += f; c->h[6] += g; c->h[7] += h;
}

static void sha256_init(sha256_ctx *c) {
    c->h[0] = 0x6a09e667UL; c->h[1] = 0xbb67ae85UL; c->h[2] = 0x3c6ef372UL; c->h[3] = 0xa54ff53aUL;
    c->h[4] = 0x510e527fUL; c->h[5] = 0x9b05688cUL; c->h[6] = 0x1f83d9abUL; c->h[7] = 0x5be0cd19UL;
    c->total = 0;
    c->used = 0;
}

static void sha256_update(sha256_ctx *c, const uint8_t *data, size_t len) {
    while (len--) {
        c->buf[c->used++] = *data++;
        c->total++;
        if (c->used == 64) {
            sha256_block(c);
            c->used = 0;
        }
    }
}

static void sha256_final(sha256_ctx *c, uint8_t out[32]) {
    uint32_t bits_hi = c->total >> 29;
    uint32_t bits_lo = c->total << 3;
    uint8_t i;
    c->buf[c->used++] = 0x80;
    if (c->used > 56) {
        while (c->used < 64) c->buf[c->used++] = 0;
        sha256_block(c);
        c->used = 0;
    }
    while (c->used < 56) c->buf[c->used++] = 0;
    for (i = 0; i < 4; i++) c->buf[56 + i] = (uint8_t)(bits_hi >> (24 - 8 * i));
    for (i = 0; i < 4; i++) c->buf[60 + i] = (uint8_t)(bits_lo >> (24 - 8 * i));
    sha256_block(c);
    for (i = 0; i < 32; i++) out[i] = (uint8_t)(c->h[i >> 2] >> (24 - 8 * (i & 3)));
}

void ts_hmac_sha256(const uint8_t *key, size_t key_len,
                    const uint8_t *msg, size_t msg_len,
                    uint8_t out[32]) {
    sha256_ctx c;
    uint8_t k[64];
    uint8_t i;
    memset(k, 0, sizeof(k));
    if (key_len > 64) {
        sha256_init(&c);
        sha256_update(&c, key, key_len);
        sha256_final(&c, k);
    } else {
        memcpy(k, key, key_len);
    }
    for (i = 0; i < 64; i++) k[i] ^= 0x36;
    sha256_init(&c);
    sha256_update(&c, k, 64);
    sha256_update(&c, msg, msg_len);
    sha256_final(&c, out);
    for (i = 0; i < 64; i++) k[i] ^= (0x36 ^ 0x5c);
    sha256_init(&c);
    sha256_update(&c, k, 64);
    sha256_update(&c, out, 32);
    sha256_final(&c, out);
    memset(k, 0, sizeof(k));
}

static void put_le16(uint8_t *p, int16_t v) {
    uint16_t u = (uint16_t)v;
    p[0] = (uint8_t)(u & 0xff);
    p[1] = (uint8_t)(u >> 8);
}

void ts_build_payload(uint8_t out[TS_PAYLOAD_LEN],
                      const ts_measurements *m,
                      uint32_t counter,
                      uint8_t osnma_status,
                      const uint8_t *key, size_t key_len) {
    uint8_t signed_part[15];
    uint8_t mac[32];
    uint8_t i;
    put_le16(&out[0], m->temperature_c100);
    put_le16(&out[2], m->humidity);
    put_le16(&out[4], m->pressure_mbar);
    out[6] = m->light;
    out[7] = m->sound;
    out[8] = m->potentiometer;
    for (i = 0; i < 4; i++) out[9 + i] = (uint8_t)(counter >> (8 * i));
    out[21] = osnma_status;
    out[22] = TS_VERSION;
    memcpy(signed_part, out, 13);
    signed_part[13] = out[21];
    signed_part[14] = out[22];
    ts_hmac_sha256(key, key_len, signed_part, sizeof(signed_part), mac);
    memcpy(&out[13], mac, TS_MAC_LEN);
}

void ts_to_hex(const uint8_t in[TS_PAYLOAD_LEN], char out[TS_PAYLOAD_LEN * 2 + 1]) {
    static const char digits[] = "0123456789ABCDEF";
    uint8_t i;
    for (i = 0; i < TS_PAYLOAD_LEN; i++) {
        out[i * 2] = digits[in[i] >> 4];
        out[i * 2 + 1] = digits[in[i] & 0x0f];
    }
    out[TS_PAYLOAD_LEN * 2] = '\0';
}
