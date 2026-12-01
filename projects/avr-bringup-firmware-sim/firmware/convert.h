/* Pure conversion and integrity helpers: no AVR registers, so they also build and test on the host. */
#ifndef CONVERT_H
#define CONVERT_H
#include <stdint.h>

#define NTC_R25_OHM     10000.0f
#define NTC_B_K         3380.0f
#define NTC_RFIX_OHM    10000.0f
#define ADC_FULL_SCALE  1024

/* Ratiometric 10-bit ADC code -> temperature in 0.01 degC. Returns INT16_MIN for open/short codes. */
int16_t ntc_code_to_centideg(uint16_t code);
/* VMON ADC code -> input voltage in mV for a given AVCC (mV) and divider ratio. */
uint16_t vmon_code_to_mv(uint16_t code, uint32_t avcc_mv, uint32_t ratio);
/* TMP102 12-bit temperature register (MSB, LSB) -> 0.01 degC. */
int16_t tmp102_raw_to_centideg(uint8_t msb, uint8_t lsb);
/* CRC-8, polynomial 0x07, init 0x00 (used for the EEPROM calibration record). */
uint8_t crc8(const uint8_t *data, uint8_t len);

/* Calibration record stored at EEPROM address 0x00 */
#define CAL_MAGIC 0x5A
typedef struct {
    uint8_t magic;
    int16_t offset_centideg;   /* added to the NTC reading */
    uint8_t crc;               /* crc8 over the first three bytes */
} cal_record_t;
/* Validate 4 raw bytes; on success fill *out and return 1, else return 0. */
uint8_t cal_decode(const uint8_t raw[4], cal_record_t *out);
#endif
