#ifndef ROBOT_HAT_PERIPHERALS_H
#define ROBOT_HAT_PERIPHERALS_H
#include <stdbool.h>
#include <stdint.h>

#define RH_LEG_OE_PIN 8u
#define RH_EXPR_OE_PIN 9u
#define RH_LED_PIN 21u
#define RH_USB_VBUS_PRESENT_N_PIN 24u

typedef struct {
    bool present, valid, pending, timed_out;
    uint16_t manufacturer, device, diagnostic;
    uint32_t sample_ms;
    int32_t shunt_count;
    uint32_t bus_count;
    int16_t temperature_count;
} rh_power_sample;

void rh_force_disabled(void);
void rh_safe_gpio_init(void);
uint8_t rh_pca_init_disabled(void);
void rh_power_init(rh_power_sample *sample);
void rh_power_poll(rh_power_sample *sample, uint32_t now_ms);
#endif
