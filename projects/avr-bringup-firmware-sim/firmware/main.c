/* SIB-1 bring-up self-test: checks every functional stage the firmware can reach and reports on UART.
 * Stage 1 supply (VMON on ADC1), stage 3 NTC front end (ADC0), stage 4 TMP102 and 24LC02 on I2C,
 * plus a cross-check between the two temperature paths. STATUS LED (PB0) on = all tests passed. */
#include <avr/io.h>
#include <avr/interrupt.h>
#include <avr/sleep.h>
#include <util/delay.h>
#include "board.h"
#include "convert.h"
#include "hal.h"

#define VIN_MIN_MV      4500
#define VIN_MAX_MV      5500
#define NTC_SAMPLES     16
#define XCHECK_MAX_CDEG 200            /* NTC and TMP102 must agree within 2.00 degC */
#define EE_TEST_ADDR    0xF8           /* last page, kept free for the pattern test */

static uint8_t passed, total;

static void result(const char *name, uint8_t ok)
{
    total++;
    passed += ok;
    uart_puts(ok ? " PASS\r\n" : " FAIL\r\n");
    (void)name;
}

static uint8_t ee_read(uint8_t addr, uint8_t *buf, uint8_t len)
{
    return twi_write_read(EEPROM_ADDR, &addr, 1, buf, len);
}

static uint8_t ee_write_page(uint8_t addr, const uint8_t *buf, uint8_t len)   /* len <= 8, page aligned */
{
    uint8_t frame[9];
    frame[0] = addr;
    for (uint8_t i = 0; i < len; i++)
        frame[i + 1] = buf[i];
    uint8_t s = twi_write(EEPROM_ADDR, frame, (uint8_t)(len + 1));
    _delay_ms(5);                                         /* t_WC write cycle */
    return s;
}

int main(void)
{
    STATUS_LED_DDR |= _BV(STATUS_LED_BIT);
    uart_init();
    adc_init();
    twi_init();
    uart_puts("SIB-1 BRING-UP v1\r\n");

    /* 1 supply */
    uint16_t vin = vmon_code_to_mv(adc_read_avg(ADC_CH_VMON, 8), BOARD_AVCC_MV, VMON_RATIO);
    uart_puts("SUPPLY mV=");
    uart_put_int(vin);
    result("supply", vin >= VIN_MIN_MV && vin <= VIN_MAX_MV);

    /* calibration record (EEPROM 0x00) */
    int16_t cal = 0;
    uint8_t raw[4];
    uint8_t ee_status = ee_read(0x00, raw, 4);
    cal_record_t rec;
    uart_puts("CAL ");
    if (ee_status) {
        uart_puts("unreadable status=0x");
        uart_put_hex(ee_status);
    } else if (cal_decode(raw, &rec)) {
        cal = rec.offset_centideg;
        uart_puts("offset=");
        uart_put_centi(cal);
        uart_puts(" crc=OK");
    } else {
        uart_puts("invalid, offset=0.00");
    }
    uart_puts("\r\n");

    /* 3 NTC front end */
    uint16_t code = adc_read_avg(ADC_CH_NTC, NTC_SAMPLES);
    int16_t t_ntc = ntc_code_to_centideg(code);
    uart_puts("NTC code=");
    uart_put_int(code);
    uint8_t ntc_ok = (t_ntc != INT16_MIN);
    if (ntc_ok) {
        t_ntc += cal;
        uart_puts(" T=");
        uart_put_centi(t_ntc);
        ntc_ok = (t_ntc >= -2000 && t_ntc <= 10000);
    } else {
        uart_puts(code < 512 ? " short" : " open");
    }
    result("ntc", ntc_ok);

    /* 4a TMP102: identity via the configuration register, then temperature */
    uint8_t ptr = 0x01, cfg[2], tr[2];
    uint8_t s = twi_write_read(TMP102_ADDR, &ptr, 1, cfg, 2);
    int16_t t_tmp = INT16_MIN;
    uart_puts("TMP102 ");
    if (s) {
        uart_puts("status=0x");
        uart_put_hex(s);
        result("tmp102", 0);
    } else {
        ptr = 0x00;
        s = twi_write_read(TMP102_ADDR, &ptr, 1, tr, 2);
        uart_puts("cfg=");
        uart_put_hex(cfg[0]);
        uart_put_hex(cfg[1]);
        uint8_t ok = !s && (cfg[0] & 0x60) == 0x60;       /* R1:R0 = 11 (12-bit) after reset */
        if (!s) {
            t_tmp = tmp102_raw_to_centideg(tr[0], tr[1]);
            uart_puts(" T=");
            uart_put_centi(t_tmp);
        }
        result("tmp102", ok);
    }

    /* cross-check of the two temperature paths */
    uart_puts("XCHECK ");
    if (ntc_ok && t_tmp != INT16_MIN) {
        int16_t d = (int16_t)(t_ntc - t_tmp);
        uart_puts("dT=");
        uart_put_centi(d);
        result("xcheck", d <= XCHECK_MAX_CDEG && d >= -XCHECK_MAX_CDEG);
    } else {
        uart_puts("skipped");
        result("xcheck", 0);
    }

    /* 4b EEPROM pattern write and read-back on the spare page */
    const uint8_t pattern[8] = {0x55, 0xAA, 0x0F, 0xF0, 0x00, 0xFF, 0x3C, 0xC3};
    uint8_t back[8] = {0};
    uint8_t good = 0;
    s = ee_write_page(EE_TEST_ADDR, pattern, 8);
    if (!s)
        s = ee_read(EE_TEST_ADDR, back, 8);
    for (uint8_t i = 0; !s && i < 8; i++)
        good += (back[i] == pattern[i]);
    uart_puts("EEPROM pattern ");
    if (s) {
        uart_puts("status=0x");
        uart_put_hex(s);
    } else {
        uart_put_int(good);
        uart_puts("/8");
    }
    result("eeprom", !s && good == 8);

    uart_puts(passed == total ? "RESULT PASS " : "RESULT FAIL ");
    uart_put_int(passed);
    uart_puts("/");
    uart_put_int(total);
    uart_puts("\r\n");
    if (passed == total)
        STATUS_LED_PORT |= _BV(STATUS_LED_BIT);
    else
        STATUS_LED_PORT &= (uint8_t)~_BV(STATUS_LED_BIT);

    while (!(UCSR0A & _BV(TXC0)))                          /* let the last byte leave */
        ;
    cli();
    sleep_mode();                                          /* simulator stops here */
    for (;;)
        ;
}
