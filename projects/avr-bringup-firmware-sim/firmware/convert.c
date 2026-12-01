#include "convert.h"
#include <math.h>

int16_t ntc_code_to_centideg(uint16_t code)
{
    if (code < 8 || code > ADC_FULL_SCALE - 8)     /* open or shorted sensor */
        return INT16_MIN;
    float ratio = (float)code / (float)ADC_FULL_SCALE;
    float r = NTC_RFIX_OHM * ratio / (1.0f - ratio);
    float inv_t = 1.0f / 298.15f + logf(r / NTC_R25_OHM) / NTC_B_K;
    float t_c = 1.0f / inv_t - 273.15f;
    return (int16_t)lroundf(t_c * 100.0f);
}

uint16_t vmon_code_to_mv(uint16_t code, uint32_t avcc_mv, uint32_t ratio)
{
    return (uint16_t)(((uint32_t)code * avcc_mv * ratio + ADC_FULL_SCALE / 2) / ADC_FULL_SCALE);
}

int16_t tmp102_raw_to_centideg(uint8_t msb, uint8_t lsb)
{
    int16_t raw = (int16_t)(((uint16_t)msb << 8) | lsb) >> 4;   /* 12-bit two's complement */
    return (int16_t)((raw * 100L) / 16);                         /* 0.0625 degC per LSB */
}

uint8_t crc8(const uint8_t *data, uint8_t len)
{
    uint8_t crc = 0x00;
    while (len--) {
        crc ^= *data++;
        for (uint8_t i = 0; i < 8; i++)
            crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x07) : (uint8_t)(crc << 1);
    }
    return crc;
}

uint8_t cal_decode(const uint8_t raw[4], cal_record_t *out)
{
    if (raw[0] != CAL_MAGIC || crc8(raw, 3) != raw[3])
        return 0;
    out->magic = raw[0];
    out->offset_centideg = (int16_t)((uint16_t)raw[1] | ((uint16_t)raw[2] << 8));
    out->crc = raw[3];
    return 1;
}
