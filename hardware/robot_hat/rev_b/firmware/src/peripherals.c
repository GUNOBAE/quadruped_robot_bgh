#include "peripherals.h"
#include "ina229_units.h"
#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "hardware/spi.h"
#include "pico/stdlib.h"
#include <string.h>

// NXP PCA9685 Rev. 4, tables 4, 5, 6 and 8. OE HIGH disables outputs.
enum { PCA_MODE1 = 0x00, PCA_MODE2 = 0x01, PCA_LED0 = 0x06,
       PCA_ALL_LED_ON_L = 0xfa, PCA_ALL_LED_OFF_H = 0xfd,
       PCA_MODE1_SLEEP_AI = 0x30, PCA_MODE2_LOW_WHEN_DISABLED = 0x04 };
// TI INA229 SLYS023A register table 7-3. These are INA229, not INA219 addresses.
enum { INA_CONFIG = 0x00, INA_ADC_CONFIG = 0x01, INA_SHUNT_CAL = 0x02,
       INA_VSHUNT = 0x04, INA_VBUS = 0x05, INA_DIETEMP = 0x06,
       INA_DIAG_ALRT = 0x0b, INA_MANUFACTURER = 0x3e, INA_DEVICE = 0x3f,
       INA_DIAG_CNVRF = 0x0002, INA_DIAG_MEMSTAT = 0x0001,
       INA_DIAG_MATHOF = 0x0200, INA_ADC_TRIGGER_ALL = 0x7b68,
       INA_ADC_SHUTDOWN = 0x0b68 };
#define INA_CS_PIN 17u
#define INA_POLL_PERIOD_MS 100u
#define INA_CONVERSION_TIMEOUT_MS 20u
#define I2C_TIMEOUT_US 5000u
static uint32_t next_trigger_ms, conversion_started_ms, last_poll_ms;

void rh_force_disabled(void) {
    gpio_put(RH_LEG_OE_PIN, true);
    gpio_put(RH_EXPR_OE_PIN, true);
}
void rh_safe_gpio_init(void) {
    // Set output latch BEFORE output direction. External pull-ups cover reset/ROM.
    gpio_init(RH_LEG_OE_PIN); gpio_init(RH_EXPR_OE_PIN);
    rh_force_disabled();
    gpio_set_dir(RH_LEG_OE_PIN, GPIO_OUT); gpio_set_dir(RH_EXPR_OE_PIN, GPIO_OUT);
    gpio_init(RH_LED_PIN); gpio_put(RH_LED_PIN, false); gpio_set_dir(RH_LED_PIN, GPIO_OUT);
    gpio_init(RH_USB_VBUS_PRESENT_N_PIN); gpio_set_dir(RH_USB_VBUS_PRESENT_N_PIN, GPIO_IN);
}
static bool pca_write(i2c_inst_t *bus, uint8_t addr, const uint8_t *bytes, size_t n) {
    return i2c_write_timeout_us(bus, addr, bytes, n, false, I2C_TIMEOUT_US) == (int)n;
}
static bool pca_read(i2c_inst_t *bus, uint8_t addr, uint8_t reg, uint8_t *value) {
    return i2c_write_timeout_us(bus, addr, &reg, 1, true, I2C_TIMEOUT_US) == 1 &&
           i2c_read_timeout_us(bus, addr, value, 1, false, I2C_TIMEOUT_US) == 1;
}
static bool pca_init_one(i2c_inst_t *bus, uint8_t addr) {
    uint8_t mode1[] = {PCA_MODE1, PCA_MODE1_SLEEP_AI};
    uint8_t mode2[] = {PCA_MODE2, PCA_MODE2_LOW_WHEN_DISABLED};
    uint8_t channels[65] = {PCA_LED0};
    for (unsigned ch = 0; ch < 16; ++ch) channels[4u + 4u * ch] = 0x10; // full OFF
    uint8_t all_off[] = {PCA_ALL_LED_ON_L, 0, 0, 0, 0x10};
    if (!pca_write(bus, addr, mode1, sizeof mode1) ||
        !pca_write(bus, addr, mode2, sizeof mode2) ||
        !pca_write(bus, addr, channels, sizeof channels) ||
        !pca_write(bus, addr, all_off, sizeof all_off)) return false;
    uint8_t m1 = 0, m2 = 0, off = 0;
    return pca_read(bus, addr, PCA_MODE1, &m1) &&
           pca_read(bus, addr, PCA_MODE2, &m2) &&
           pca_read(bus, addr, PCA_ALL_LED_OFF_H, &off) &&
           (m1 & 0x7fu) == PCA_MODE1_SLEEP_AI && m2 == PCA_MODE2_LOW_WHEN_DISABLED &&
           (off & 0x10u) != 0;
}
uint8_t rh_pca_init_disabled(void) {
    rh_force_disabled();
    i2c_init(i2c0, 400000); i2c_init(i2c1, 400000);
    for (unsigned pin = 4; pin <= 7; ++pin) {
        gpio_set_function(pin, GPIO_FUNC_I2C);
        // The PCB provides external pull-ups; no dependency on weak internal pulls.
    }
    uint8_t result = pca_init_one(i2c0, 0x40) ? 1u : 0u;
    if (pca_init_one(i2c1, 0x41)) result |= 2u;
    return result;
}
static uint32_t ina_read(uint8_t reg, unsigned bytes) {
    uint8_t tx[4] = {(uint8_t)((reg << 2) | 1u), 0, 0, 0}, rx[4] = {0};
    gpio_put(INA_CS_PIN, false);
    spi_write_read_blocking(spi0, tx, rx, bytes + 1u);
    gpio_put(INA_CS_PIN, true);
    uint32_t value = 0;
    for (unsigned i = 1; i <= bytes; ++i) value = (value << 8) | rx[i];
    return value;
}
static void ina_write(uint8_t reg, uint16_t value) {
    uint8_t tx[3] = {(uint8_t)(reg << 2), (uint8_t)(value >> 8), (uint8_t)value};
    gpio_put(INA_CS_PIN, false);
    spi_write_blocking(spi0, tx, sizeof tx);
    gpio_put(INA_CS_PIN, true);
}
void rh_power_init(rh_power_sample *s) {
    memset(s, 0, sizeof *s);
    gpio_init(INA_CS_PIN); gpio_put(INA_CS_PIN, true); gpio_set_dir(INA_CS_PIN, GPIO_OUT);
    spi_init(spi0, 1000000);
    // TI 7.5.1: data sampled on falling edge; idle low, first rising edge shifts data.
    spi_set_format(spi0, 8, SPI_CPOL_0, SPI_CPHA_1, SPI_MSB_FIRST);
    gpio_set_function(16, GPIO_FUNC_SPI); gpio_set_function(18, GPIO_FUNC_SPI);
    gpio_set_function(19, GPIO_FUNC_SPI);
    gpio_init(20); gpio_set_dir(20, GPIO_IN);
    s->manufacturer = (uint16_t)ina_read(INA_MANUFACTURER, 2);
    s->device = (uint16_t)ina_read(INA_DEVICE, 2);
    if (s->manufacturer != 0x5449u || (s->device & 0xfff0u) != 0x2290u) return;
    ina_write(INA_CONFIG, 0x8000); sleep_ms(2);
    ina_write(INA_CONFIG, 0);       // ADCRANGE = 0; no temperature compensation.
    ina_write(INA_ADC_CONFIG, INA_ADC_SHUTDOWN);
    ina_write(INA_SHUNT_CAL, 0);    // Explicitly no current/power calibration yet.
    s->present = ina_read(INA_CONFIG, 2) == 0u &&
                 ina_read(INA_ADC_CONFIG, 2) == INA_ADC_SHUTDOWN &&
                 ina_read(INA_SHUNT_CAL, 2) == 0u;
    next_trigger_ms = 0; last_poll_ms = 0;
}
void rh_power_poll(rh_power_sample *s, uint32_t now_ms) {
    if (!s->present || now_ms == last_poll_ms) return;
    last_poll_ms = now_ms;
    if (!s->pending) {
        if ((int32_t)(now_ms - next_trigger_ms) < 0) return;
        (void)ina_read(INA_DIAG_ALRT, 2);
        ina_write(INA_ADC_CONFIG, INA_ADC_TRIGGER_ALL);
        s->pending = true; conversion_started_ms = now_ms;
        next_trigger_ms = now_ms + INA_POLL_PERIOD_MS;
        return;
    }
    uint16_t diag = (uint16_t)ina_read(INA_DIAG_ALRT, 2);
    if (diag & INA_DIAG_CNVRF) {
        // Triggered conversion has stopped; all three registers belong to this cycle.
        uint32_t shunt = ina_read(INA_VSHUNT, 3), bus = ina_read(INA_VBUS, 3);
        uint16_t temp = (uint16_t)ina_read(INA_DIETEMP, 2);
        s->diagnostic = diag; s->sample_ms = now_ms;
        s->shunt_count = ina229_signed20(shunt); s->bus_count = (bus >> 4) & 0xfffffu;
        s->temperature_count = (int16_t)temp;
        s->valid = (diag & INA_DIAG_MEMSTAT) && !(diag & INA_DIAG_MATHOF) &&
                   !(shunt & 0xfu) && !(bus & 0x80000fu);
        s->pending = false; s->timed_out = false;
    } else if ((uint32_t)(now_ms - conversion_started_ms) > INA_CONVERSION_TIMEOUT_MS) {
        s->valid = false; s->pending = false; s->timed_out = true;
    }
}
