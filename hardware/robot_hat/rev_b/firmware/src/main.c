#include "protocol.h"
#include "peripherals.h"
#include "ina229_units.h"
#include "pico/stdlib.h"
#include "hardware/uart.h"
#include "hardware/watchdog.h"

#define RH_COMMAND_TIMEOUT_MS 250u
#define RH_HW_WATCHDOG_MS 500u
#define RH_FIRMWARE_VERSION 0x00010000u
enum {
    F_CALIBRATION_REQUIRED = 1u << 0, F_PCA_LEG_INIT = 1u << 1,
    F_PCA_EXPR_INIT = 1u << 2, F_INA_INIT = 1u << 3,
    F_COMMAND_TIMEOUT = 1u << 4, F_BAD_FRAME = 1u << 5,
    F_WATCHDOG_RESET = 1u << 6, F_INA_TIMEOUT = 1u << 7,
    F_BAD_SEQUENCE = 1u << 8, F_UART_TX_TIMEOUT = 1u << 9
};
static uint32_t faults = F_CALIBRATION_REQUIRED, last_heartbeat_ms;
static uint16_t last_sequence;
static bool session_active;
static uint8_t pca_ready;
static rh_power_sample power_sample;

static uint32_t clock_ms(void) { return (uint32_t)(time_us_64() / 1000u); }
static void fault(uint32_t bit) { faults |= bit; rh_force_disabled(); }

static void respond(const rh_frame *request, const uint8_t *payload, uint16_t length) {
    uint8_t bytes[RH_MAX_FRAME];
    size_t n = rh_encode(bytes, (uint8_t)(request->command | 0x80u),
                         request->sequence, payload, length);
    uint64_t deadline = time_us_64() + 10000u;
    for (size_t i = 0; i < n; ++i) {
        while (!uart_is_writable(uart0)) {
            if (time_us_64() > deadline) { fault(F_UART_TX_TIMEOUT); return; }
            tight_loop_contents();
        }
        uart_putc_raw(uart0, bytes[i]);
    }
}
static void result(const rh_frame *request, enum rh_result code) {
    uint8_t byte = (uint8_t)code;
    respond(request, &byte, 1);
}
static void status(const rh_frame *request) {
    uint8_t p[23] = {RH_OK};
    rh_put_u32(p + 1, faults); rh_put_u32(p + 5, clock_ms());
    p[9] = pca_ready; p[10] = power_sample.present; p[11] = session_active;
    p[12] = 0;                  // This image NEVER enables PWM outputs.
    rh_put_u16(p + 13, 0);       // No servo calibration has been supplied.
    rh_put_u32(p + 15, RH_FIRMWARE_VERSION);
    rh_put_u16(p + 19, last_sequence); rh_put_u16(p + 21, RH_COMMAND_TIMEOUT_MS);
    respond(request, p, sizeof p);
}
static void power_status(const rh_frame *request) {
    uint8_t p[32] = {power_sample.valid ? RH_OK : RH_DEVICE_NOT_READY};
    p[1] = (power_sample.present ? 1u : 0u) | (power_sample.valid ? 2u : 0u) |
           (power_sample.pending ? 4u : 0u) | 8u; // bit 3: raw-voltage-only telemetry
    rh_put_u16(p + 2, power_sample.diagnostic); rh_put_u32(p + 4, power_sample.sample_ms);
    rh_put_u32(p + 8, (uint32_t)power_sample.shunt_count);
    rh_put_u32(p + 12, power_sample.bus_count);
    rh_put_u16(p + 16, (uint16_t)power_sample.temperature_count);
    rh_put_u16(p + 18, 0);
    rh_put_u32(p + 20, ina229_bus_uv(power_sample.bus_count));
    rh_put_u32(p + 24, (uint32_t)ina229_shunt_nv(power_sample.shunt_count));
    rh_put_u32(p + 28, (uint32_t)ina229_temp_mc(power_sample.temperature_count));
    respond(request, p, sizeof p);
}
static void dispatch(const rh_frame *request, uint32_t now_ms) {
    // Valid DISABLE may always be acted on, even without a session or fresh sequence.
    if (request->command == RH_DISABLE_OUTPUTS) {
        rh_force_disabled();
        result(request, request->length ? RH_BAD_LENGTH : RH_OK);
        return;
    }
    if (request->command == RH_HELLO && request->length == 0) {
        rh_force_disabled();
        session_active = true; last_sequence = request->sequence; last_heartbeat_ms = now_ms;
        status(request);
        return;
    }
    if (request->length && request->command != RH_SET_TARGETS) {
        result(request, RH_BAD_LENGTH); return;
    }
    if (!session_active) { result(request, RH_NO_SESSION); return; }
    if (!rh_sequence_newer(request->sequence, last_sequence)) {
        fault(F_BAD_SEQUENCE); result(request, RH_BAD_SEQUENCE); return;
    }
    last_sequence = request->sequence;
    switch (request->command) {
    case RH_GET_STATUS: status(request); break;
    case RH_PING: last_heartbeat_ms = now_ms; result(request, RH_OK); break;
    case RH_GET_POWER: power_status(request); break;
    case RH_SET_TARGETS:
    case RH_ENABLE_OUTPUTS:
        rh_force_disabled(); result(request, RH_CALIBRATION_REQUIRED); break;
    default: result(request, RH_UNSUPPORTED); break;
    }
}

int main(void) {
    rh_safe_gpio_init();
    if (watchdog_caused_reboot()) fault(F_WATCHDOG_RESET);
    watchdog_enable(RH_HW_WATCHDOG_MS, false);
    uart_init(uart0, 115200);
    gpio_set_function(0, GPIO_FUNC_UART); gpio_set_function(1, GPIO_FUNC_UART);
    gpio_pull_up(1); // Idle high while the Pi-side translator is powered off / high impedance.
    uart_set_hw_flow(uart0, false, false); uart_set_format(uart0, 8, 1, UART_PARITY_NONE);
    uart_set_fifo_enabled(uart0, true);

    pca_ready = rh_pca_init_disabled();
    if (!(pca_ready & 1u)) fault(F_PCA_LEG_INIT);
    if (!(pca_ready & 2u)) fault(F_PCA_EXPR_INIT);
    rh_power_init(&power_sample);
    if (!power_sample.present) fault(F_INA_INIT);

    rh_parser parser = {0};
    rh_frame frame;
    for (;;) {
        rh_force_disabled(); // Deliberate permanent bring-up interlock; no enable path exists.
        uint32_t now_ms = clock_ms();
        if (session_active && (uint32_t)(now_ms - last_heartbeat_ms) > RH_COMMAND_TIMEOUT_MS) {
            session_active = false; fault(F_COMMAND_TIMEOUT);
        }
        if (rh_parser_expire(&parser, now_ms)) fault(F_BAD_FRAME);
        for (unsigned budget = 0; budget < 64 && uart_is_readable(uart0); ++budget) {
            int parsed = rh_parser_feed(&parser, (uint8_t)uart_getc(uart0), clock_ms(), &frame);
            if (parsed < 0) fault(F_BAD_FRAME);
            else if (parsed > 0) dispatch(&frame, clock_ms());
        }
        rh_power_poll(&power_sample, clock_ms());
        if (power_sample.timed_out) fault(F_INA_TIMEOUT);
        gpio_put(RH_LED_PIN, ((clock_ms() / 500u) & 1u) != 0);
        watchdog_update();
        sleep_us(100);
    }
}
