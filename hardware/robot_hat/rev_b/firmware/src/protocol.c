#include "protocol.h"
#include <string.h>

uint16_t rh_crc16(const uint8_t *bytes, size_t length) {
    uint16_t crc = 0xffffu;
    for (size_t i = 0; i < length; ++i) {
        crc ^= (uint16_t)bytes[i] << 8;
        for (unsigned bit = 0; bit < 8; ++bit)
            crc = (uint16_t)((crc & 0x8000u) ? ((uint32_t)crc << 1) ^ 0x1021u : (uint32_t)crc << 1);
    }
    return crc;
}
uint16_t rh_get_u16(const uint8_t *p) { return (uint16_t)p[0] | ((uint16_t)p[1] << 8); }
void rh_put_u16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
void rh_put_u32(uint8_t *p, uint32_t v) {
    for (unsigned i = 0; i < 4; ++i) p[i] = (uint8_t)(v >> (8u * i));
}
bool rh_sequence_newer(uint16_t next, uint16_t previous) {
    uint16_t delta = (uint16_t)(next - previous);
    return delta != 0u && delta < 0x8000u;
}
bool rh_parser_expire(rh_parser *p, uint32_t now_ms) {
    if (p->used && (uint32_t)(now_ms - p->last_byte_ms) > RH_FRAME_GAP_MS) {
        p->used = p->expected = 0;
        return true;
    }
    return false;
}
int rh_parser_feed(rh_parser *p, uint8_t byte, uint32_t now_ms, rh_frame *out) {
    bool expired = rh_parser_expire(p, now_ms);
    p->last_byte_ms = now_ms;
    if (!p->used) {
        if (byte == 0xa5u) p->data[p->used++] = byte;
        return expired ? -1 : 0;
    }
    if (p->used == 1u) {
        if (byte == 0x5au) p->data[p->used++] = byte;
        else if (byte != 0xa5u) p->used = 0;
        return 0;
    }
    p->data[p->used++] = byte;
    if (p->used == 8u) {
        uint16_t n = rh_get_u16(p->data + 6);
        if (p->data[2] != RH_PROTOCOL_VERSION || n > RH_MAX_PAYLOAD) {
            p->used = p->expected = 0;
            return -1;
        }
        p->expected = (size_t)n + 10u;
    }
    if (p->expected && p->used == p->expected) {
        size_t total = p->expected;
        p->used = p->expected = 0;
        if (rh_crc16(p->data + 2, total - 4u) != rh_get_u16(p->data + total - 2u)) return -1;
        out->command = p->data[3];
        out->sequence = rh_get_u16(p->data + 4);
        out->length = rh_get_u16(p->data + 6);
        memcpy(out->payload, p->data + 8, out->length);
        return 1;
    }
    return 0;
}
size_t rh_encode(uint8_t *out, uint8_t command, uint16_t sequence,
                 const uint8_t *payload, uint16_t length) {
    if (length > RH_MAX_PAYLOAD) return 0;
    out[0] = 0xa5; out[1] = 0x5a; out[2] = RH_PROTOCOL_VERSION; out[3] = command;
    rh_put_u16(out + 4, sequence); rh_put_u16(out + 6, length);
    if (length) memcpy(out + 8, payload, length);
    rh_put_u16(out + 8u + length, rh_crc16(out + 2, 6u + length));
    return (size_t)length + 10u;
}
