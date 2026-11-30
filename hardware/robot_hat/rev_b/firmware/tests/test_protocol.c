#include "protocol.h"
#include "ina229_units.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static int feed(rh_parser *p, const uint8_t *b, size_t n, rh_frame *f) {
    int result = 0;
    for (size_t i = 0; i < n; ++i) result = rh_parser_feed(p, b[i], (uint32_t)i, f);
    return result;
}
int main(void) {
    assert(rh_crc16((const uint8_t *)"123456789", 9) == 0x29b1u);
    assert(rh_sequence_newer(0, 65535));
    assert(!rh_sequence_newer(10, 10));
    assert(!rh_sequence_newer(9, 10));
    assert(!rh_sequence_newer(32768, 0));
    uint8_t bytes[RH_MAX_FRAME], payload[RH_MAX_PAYLOAD];
    for (unsigned i = 0; i < sizeof payload; ++i) payload[i] = (uint8_t)(i ^ 0x5a);
    rh_parser p = {0}; rh_frame f;
    size_t n = rh_encode(bytes, RH_SET_TARGETS, 1234, payload, sizeof payload);
    assert(n == RH_MAX_FRAME && feed(&p, bytes, n, &f) == 1);
    assert(f.sequence == 1234 && f.length == sizeof payload);
    assert(memcmp(f.payload, payload, sizeof payload) == 0);
    bytes[12] ^= 1u; assert(feed(&p, bytes, n, &f) == -1);
    n = rh_encode(bytes, RH_HELLO, 65535, NULL, 0);
    assert(feed(&p, bytes, n, &f) == 1 && f.length == 0);
    bytes[2] = 2; assert(feed(&p, bytes, 8, &f) == -1); // version mismatch
    bytes[2] = 1; bytes[6] = RH_MAX_PAYLOAD + 1u;
    assert(feed(&p, bytes, 8, &f) == -1);              // oversized length
    p = (rh_parser){0};
    assert(rh_parser_feed(&p, 0xa5, UINT32_MAX - 10u, &f) == 0);
    assert(rh_parser_expire(&p, 45));                 // timestamp wrap and partial timeout
    n = rh_encode(bytes, RH_HELLO, 1, NULL, 0);
    assert(feed(&p, bytes, n, &f) == 1);              // recovery after timeout
    assert(ina229_signed20(0x7ffff0u) == 524287);
    assert(ina229_signed20(0x800000u) == -524288);
    assert(ina229_signed20(0xff3800u) == -3200);
    assert(ina229_bus_uv(61440) == 12000000);
    assert(ina229_shunt_nv(3200) == 1000000);
    assert(ina229_shunt_nv(-3200) == -1000000);
    assert(ina229_temp_mc(3200) == 25000);
    assert(ina229_temp_mc(-3200) == -25000);
    puts("PASS: frame validation, wrap/timeout recovery, CRC known vector, INA229 signed/unit conversions");
    return 0;
}
