#ifndef ROBOT_HAT_PROTOCOL_H
#define ROBOT_HAT_PROTOCOL_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define RH_PROTOCOL_VERSION 1u
#define RH_MAX_PAYLOAD 64u
#define RH_MAX_FRAME (RH_MAX_PAYLOAD + 10u)
#define RH_FRAME_GAP_MS 50u

enum rh_command {
    RH_HELLO = 0x01, RH_GET_STATUS = 0x02, RH_PING = 0x03,
    RH_SET_TARGETS = 0x10, RH_ENABLE_OUTPUTS = 0x11,
    RH_DISABLE_OUTPUTS = 0x12, RH_GET_POWER = 0x20, RH_CLEAR_FAULT = 0x30
};
enum rh_result {
    RH_OK = 0, RH_BAD_LENGTH = 1, RH_NO_SESSION = 2,
    RH_BAD_SEQUENCE = 3, RH_CALIBRATION_REQUIRED = 4,
    RH_UNSUPPORTED = 5, RH_DEVICE_NOT_READY = 6
};
typedef struct {
    uint8_t command;
    uint16_t sequence, length;
    uint8_t payload[RH_MAX_PAYLOAD];
} rh_frame;
typedef struct {
    uint8_t data[RH_MAX_FRAME];
    size_t used, expected;
    uint32_t last_byte_ms;
} rh_parser;

uint16_t rh_crc16(const uint8_t *bytes, size_t length);
uint16_t rh_get_u16(const uint8_t *p);
void rh_put_u16(uint8_t *p, uint16_t value);
void rh_put_u32(uint8_t *p, uint32_t value);
bool rh_sequence_newer(uint16_t next, uint16_t previous);
// Returns 1 for a valid frame, 0 while collecting, -1 for a rejected frame.
int rh_parser_feed(rh_parser *p, uint8_t byte, uint32_t now_ms, rh_frame *out);
bool rh_parser_expire(rh_parser *p, uint32_t now_ms);
size_t rh_encode(uint8_t *out, uint8_t command, uint16_t sequence,
                 const uint8_t *payload, uint16_t length);
#endif
