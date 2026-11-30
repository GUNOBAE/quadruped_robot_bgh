#ifndef ROBOT_HAT_INA229_UNITS_H
#define ROBOT_HAT_INA229_UNITS_H
#include <stdint.h>
// TI SLYS023A, tables 7-9 through 7-11. ADCRANGE = 0.
static inline int32_t ina229_signed20(uint32_t register24) {
    uint32_t value = (register24 >> 4) & 0xfffffu;
    return (int32_t)(value & 0x7ffffu) - (int32_t)(value & 0x80000u);
}
static inline uint32_t ina229_bus_uv(uint32_t count20) {
    return (uint32_t)(((uint64_t)count20 * 3125u) / 16u);
}
static inline int32_t ina229_shunt_nv(int32_t count20) {
    return (int32_t)(((int64_t)count20 * 625) / 2);
}
static inline int32_t ina229_temp_mc(int16_t count16) {
    return ((int32_t)count16 * 125) / 16;
}
#endif
