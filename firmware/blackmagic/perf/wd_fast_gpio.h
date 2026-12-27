/* Classic ESP32 direct SWD GPIO. SPDX-License-Identifier: GPL-3.0-or-later */
#pragma once
#include "soc/soc.h"
#include "soc/gpio_reg.h"
#include "esp_cpu.h"

#if CONFIG_IDF_TARGET_ESP32 && SWCLK_PIN < 32 && SWDIO_PIN < 32
extern uint32_t clock_half_cycles;
static inline __attribute__((always_inline)) void wd_clock_wait(void)
{
    const uint32_t cycles = clock_half_cycles;
    if (cycles > 1U) {
        const uint32_t start = esp_cpu_get_cycle_count();
        while ((uint32_t)(esp_cpu_get_cycle_count() - start) < cycles)
            __asm__ volatile("nop");
    }
}
static inline __attribute__((always_inline)) void wd_gpio_write(unsigned pin, bool value)
{
    if (pin < 32U) {
        REG_WRITE(value ? GPIO_OUT_W1TS_REG : GPIO_OUT_W1TC_REG, 1U << pin);
        if (pin == SWCLK_PIN)
            wd_clock_wait();
    } else {
        gpio_set_level(pin, value);
    }
}
#undef gpio_set_val
#undef gpio_set
#undef gpio_clear
#undef gpio_get
#define gpio_set_val(port, pin, value) wd_gpio_write((pin), (value))
#define gpio_set(port, pin) wd_gpio_write((pin), true)
#define gpio_clear(port, pin) wd_gpio_write((pin), false)
#define gpio_get(port, pin) ((pin) < 32U ? !!(REG_READ(GPIO_IN_REG) & (1U << (pin))) : gpio_get_level(pin))
static inline void wd_swd_gpio_init(void)
{
    /* Keep the input path enabled while switching only output-enable on turns. */
    gpio_set_direction(SWDIO_PIN, GPIO_MODE_INPUT_OUTPUT);
    gpio_set_pull_mode(SWDIO_PIN, GPIO_FLOATING);
}
#undef SWDIO_MODE_FLOAT
#undef SWDIO_MODE_DRIVE
#define SWDIO_MODE_FLOAT() REG_WRITE(GPIO_ENABLE_W1TC_REG, 1U << SWDIO_PIN)
#define SWDIO_MODE_DRIVE() REG_WRITE(GPIO_ENABLE_W1TS_REG, 1U << SWDIO_PIN)
#else
static inline void wd_swd_gpio_init(void) {}
#endif
