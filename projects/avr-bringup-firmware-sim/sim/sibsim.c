/* sibsim: runs the SIB-1 bring-up firmware on simavr's ATmega328P with models of the board around it.
 *
 *  - ADC0 / ADC1 driven with the NTC front-end and VIN/3 voltages (millivolts, from the command line)
 *  - TMP102 model at I2C 0x48 (pointer, temperature and configuration registers)
 *  - 24LC02 model at I2C 0x50 (256 bytes, 8-byte page write wrap, optional stuck-at-0 bit fault)
 *  - UART0 output captured to stdout; STATUS LED (PB0) state and simulated time reported at the end
 *
 * usage: sibsim firmware.elf [--ntc-mv N] [--vin-mv N] [--tmp102-cdeg N] [--no-tmp102] [--no-eeprom]
 *                            [--eeprom-stuck-bit] [--cal-offset-cdeg N] [--cal-corrupt]
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "sim_avr.h"
#include "sim_elf.h"
#include "avr_adc.h"
#include "avr_twi.h"
#include "avr_uart.h"
#include "avr_ioport.h"

typedef struct {
    avr_irq_t *irq;              /* [0] input to the AVR, [1] output from the AVR */
    uint8_t addr8;               /* 8-bit write address */
    uint8_t selected, index, ptr;
    uint8_t mem[256];
    int present, stuck_bit, is_tmp102;
    int16_t temp_cdeg;
} i2c_dev_t;

static uint32_t ntc_mv = 1650, vin_mv = 5000;
static int led_on = 0;

static void tmp102_regs(i2c_dev_t *d)
{
    /* temperature register: 12-bit, 0.0625 degC per LSB, left aligned */
    long raw = lround(d->temp_cdeg / 6.25);
    uint16_t reg = (uint16_t)((raw & 0x0FFF) << 4);
    d->mem[0] = reg >> 8;
    d->mem[1] = reg & 0xFF;
    d->mem[2] = 0x60;            /* configuration register after power-up: 0x60A0 */
    d->mem[3] = 0xA0;
}

static void i2c_hook(struct avr_irq_t *irq, uint32_t value, void *param)
{
    (void)irq;
    i2c_dev_t *d = param;
    avr_twi_msg_irq_t v;
    v.u.v = value;
    if (getenv("SIBSIM_TRACE"))
        fprintf(stderr, "[%s] msg=%02X addr=%02X data=%02X\n", d->is_tmp102 ? "tmp" : "ee", v.u.twi.msg, v.u.twi.addr, v.u.twi.data);
    if (!d->present)
        return;                                              /* no ACK: the master sees an address NACK */
    if (v.u.twi.msg & TWI_COND_STOP) {
        d->selected = 0;
        d->index = 0;
    }
    if (v.u.twi.msg & TWI_COND_START) {
        d->selected = 0;
        d->index = 0;
        if ((v.u.twi.addr & 0xFE) == d->addr8) {
            d->selected = v.u.twi.addr;
            avr_raise_irq(d->irq + TWI_IRQ_INPUT, avr_twi_irq_msg(TWI_COND_ACK, d->selected, 1));
        }
    }
    if (!d->selected)
        return;
    if (v.u.twi.msg & TWI_COND_WRITE) {
        avr_raise_irq(d->irq + TWI_IRQ_INPUT, avr_twi_irq_msg(TWI_COND_ACK, d->selected, 1));
        if (d->index == 0) {
            d->ptr = v.u.twi.data;                               /* register / memory address */
        } else if (!d->is_tmp102) {
            uint8_t data = v.u.twi.data;
            if (d->stuck_bit && d->ptr >= 0xF8)
                data &= (uint8_t)~0x10;                          /* bit 4 stuck at 0 in the last page */
            d->mem[d->ptr] = data;
            d->ptr = (uint8_t)((d->ptr & 0xF8) | ((d->ptr + 1) & 0x07));   /* page wrap */
        }
        d->index++;
    }
    if (v.u.twi.msg & TWI_COND_READ) {
        uint8_t data;
        if (d->is_tmp102) {
            uint8_t reg = d->ptr & 0x03;
            data = d->mem[(reg == 1 ? 2 : 0) + (d->index & 1)];
            d->index++;
        } else {
            data = d->mem[d->ptr++];
        }
        avr_raise_irq(d->irq + TWI_IRQ_INPUT, avr_twi_irq_msg(TWI_COND_READ, d->selected, data));
    }
}

static void attach(avr_t *avr, i2c_dev_t *d, const char *name)
{
    const char *names[2] = {name, name};
    d->irq = avr_alloc_irq(&avr->irq_pool, 0, 2, names);
    avr_irq_register_notify(d->irq + TWI_IRQ_OUTPUT, i2c_hook, d);
    avr_connect_irq(avr_io_getirq(avr, AVR_IOCTL_TWI_GETIRQ(0), TWI_IRQ_OUTPUT), d->irq + TWI_IRQ_OUTPUT);
    avr_connect_irq(d->irq + TWI_IRQ_INPUT, avr_io_getirq(avr, AVR_IOCTL_TWI_GETIRQ(0), TWI_IRQ_INPUT));
}

static void adc_trigger(struct avr_irq_t *irq, uint32_t value, void *param)
{
    (void)irq;
    avr_t *avr = param;
    union { uint32_t v; avr_adc_mux_t m; } u = {.v = value};
    avr_adc_mux_t mux = u.m;
    if (mux.kind != ADC_MUX_SINGLE)
        return;
    uint32_t mv = (mux.src == 0) ? ntc_mv : (mux.src == 1) ? vin_mv / 3 : 0;
    avr_raise_irq(avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_ADC0 + mux.src), mv);
}

static void uart_out(struct avr_irq_t *irq, uint32_t value, void *param)
{
    (void)irq;
    (void)param;
    if (value != '\r')
        putchar((int)value);
}

static void led_hook(struct avr_irq_t *irq, uint32_t value, void *param)
{
    (void)irq;
    (void)param;
    led_on = (int)value;
}

int main(int argc, char **argv)
{
    if (argc < 2) {
        fprintf(stderr, "usage: %s firmware.elf [options]\n", argv[0]);
        return 2;
    }
    i2c_dev_t tmp = {.addr8 = 0x48 << 1, .present = 1, .is_tmp102 = 1, .temp_cdeg = 2500};
    i2c_dev_t ee = {.addr8 = 0x50 << 1, .present = 1};
    memset(ee.mem, 0xFF, sizeof ee.mem);
    int16_t cal_offset = 0;
    int cal_corrupt = 0, tmp_set = 0;
    for (int i = 2; i < argc; i++) {
        if (!strcmp(argv[i], "--ntc-mv") && i + 1 < argc) ntc_mv = (uint32_t)atoi(argv[++i]);
        else if (!strcmp(argv[i], "--vin-mv") && i + 1 < argc) vin_mv = (uint32_t)atoi(argv[++i]);
        else if (!strcmp(argv[i], "--tmp102-cdeg") && i + 1 < argc) { tmp.temp_cdeg = (int16_t)atoi(argv[++i]); tmp_set = 1; }
        else if (!strcmp(argv[i], "--no-tmp102")) tmp.present = 0;
        else if (!strcmp(argv[i], "--no-eeprom")) ee.present = 0;
        else if (!strcmp(argv[i], "--eeprom-stuck-bit")) ee.stuck_bit = 1;
        else if (!strcmp(argv[i], "--cal-offset-cdeg") && i + 1 < argc) cal_offset = (int16_t)atoi(argv[++i]);
        else if (!strcmp(argv[i], "--cal-corrupt")) cal_corrupt = 1;
        else { fprintf(stderr, "unknown option %s\n", argv[i]); return 2; }
    }
    (void)tmp_set;
    tmp102_regs(&tmp);
    /* calibration record at 0x00: magic, offset (LE), crc8 */
    uint8_t rec[3] = {0x5A, (uint8_t)(cal_offset & 0xFF), (uint8_t)((uint16_t)cal_offset >> 8)};
    uint8_t crc = 0;
    for (int k = 0; k < 3; k++) {
        crc ^= rec[k];
        for (int b = 0; b < 8; b++) crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x07) : (uint8_t)(crc << 1);
    }
    memcpy(ee.mem, rec, 3);
    ee.mem[3] = cal_corrupt ? (uint8_t)(crc ^ 0x01) : crc;

    elf_firmware_t fw;
    memset(&fw, 0, sizeof fw);
    if (elf_read_firmware(argv[1], &fw)) {
        fprintf(stderr, "cannot read %s\n", argv[1]);
        return 2;
    }
    avr_t *avr = avr_make_mcu_by_name("atmega328p");
    avr_init(avr);
    avr_load_firmware(avr, &fw);
    avr->frequency = 8000000;
    avr->vcc = avr->avcc = avr->aref = 3300;
    avr->log = LOG_NONE;

    uint32_t flags = 0;
    avr_ioctl(avr, AVR_IOCTL_UART_GET_FLAGS('0'), &flags);
    flags &= ~AVR_UART_FLAG_STDIO;
    avr_ioctl(avr, AVR_IOCTL_UART_SET_FLAGS('0'), &flags);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUTPUT), uart_out, NULL);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_OUT_TRIGGER), adc_trigger, avr);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('B'), 0), led_hook, NULL);
    attach(avr, &tmp, "tmp102");
    attach(avr, &ee, "24lc02");

    int state = cpu_Running;
    const avr_cycle_count_t limit = 8000000ULL * 5;              /* 5 s of simulated time */
    while (state != cpu_Done && state != cpu_Crashed && avr->cycle < limit)
        state = avr_run(avr);
    fflush(stdout);
    printf("SIM state=%s cycles=%llu time_ms=%.3f led=%d ee_test_page=",
           state == cpu_Done ? "done" : state == cpu_Crashed ? "crashed" : "timeout",
           (unsigned long long)avr->cycle, avr->cycle / 8000.0, led_on);
    for (int k = 0xF8; k < 0x100; k++)
        printf("%02X", ee.mem[k]);
    printf("\n");
    return state == cpu_Done ? 0 : 1;
}
