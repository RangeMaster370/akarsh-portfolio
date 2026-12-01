/* Minimal register-level drivers for the SIB-1 bring-up firmware */
#ifndef HAL_H
#define HAL_H
#include <stdint.h>

void uart_init(void);
void uart_puts(const char *s);
void uart_put_int(int32_t v);
void uart_put_centi(int32_t centi);         /* prints -12.34 style */
void uart_put_hex(uint8_t v);

void adc_init(void);
uint16_t adc_read_avg(uint8_t channel, uint8_t samples);   /* mean of samples, rounded */

void twi_init(void);
/* Each returns 0 on success, otherwise the TWI status byte that failed (e.g. 0x20 = address NACK). */
uint8_t twi_write(uint8_t addr7, const uint8_t *data, uint8_t len);
uint8_t twi_write_read(uint8_t addr7, const uint8_t *wdata, uint8_t wlen, uint8_t *rdata, uint8_t rlen);
#endif
