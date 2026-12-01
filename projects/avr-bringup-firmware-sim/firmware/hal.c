#include "hal.h"
#include "board.h"
#include <avr/io.h>
#include <util/twi.h>

/* ---------------- UART: 38400 8N1 with U2X ---------------- */
void uart_init(void)
{
    uint16_t ubrr = (uint16_t)((F_CPU + 4UL * UART_BAUD) / (8UL * UART_BAUD) - 1UL);
    UBRR0H = (uint8_t)(ubrr >> 8);
    UBRR0L = (uint8_t)ubrr;
    UCSR0A = _BV(U2X0);
    UCSR0B = _BV(TXEN0) | _BV(RXEN0);
    UCSR0C = _BV(UCSZ01) | _BV(UCSZ00);
}

static void uart_putc(char c)
{
    while (!(UCSR0A & _BV(UDRE0)))
        ;
    UDR0 = (uint8_t)c;
}

void uart_puts(const char *s)
{
    while (*s)
        uart_putc(*s++);
}

void uart_put_int(int32_t v)
{
    char buf[12];
    uint8_t i = 0;
    uint32_t u = (v < 0) ? (uint32_t)(-v) : (uint32_t)v;
    if (v < 0)
        uart_putc('-');
    do {
        buf[i++] = (char)('0' + u % 10);
        u /= 10;
    } while (u);
    while (i)
        uart_putc(buf[--i]);
}

void uart_put_centi(int32_t centi)
{
    if (centi < 0) {
        uart_putc('-');
        centi = -centi;
    }
    uart_put_int(centi / 100);
    uart_putc('.');
    uint8_t frac = (uint8_t)(centi % 100);
    uart_putc((char)('0' + frac / 10));
    uart_putc((char)('0' + frac % 10));
}

void uart_put_hex(uint8_t v)
{
    const char *h = "0123456789ABCDEF";
    uart_putc(h[v >> 4]);
    uart_putc(h[v & 0x0F]);
}

/* ---------------- ADC: AVCC reference, 125 kHz clock ---------------- */
void adc_init(void)
{
    ADMUX = _BV(REFS0);                                  /* AVCC reference, ratiometric to the divider */
    ADCSRA = _BV(ADEN) | _BV(ADPS2) | _BV(ADPS1);        /* 8 MHz / 64 = 125 kHz */
    DIDR0 = _BV(ADC0D) | _BV(ADC1D);                     /* disable digital inputs on analog pins */
}

static uint16_t adc_read(uint8_t channel)
{
    ADMUX = (uint8_t)(_BV(REFS0) | (channel & 0x0F));
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC))
        ;
    return ADC;
}

uint16_t adc_read_avg(uint8_t channel, uint8_t samples)
{
    uint32_t sum = 0;
    (void)adc_read(channel);                             /* discard first conversion after a mux change */
    for (uint8_t i = 0; i < samples; i++)
        sum += adc_read(channel);
    return (uint16_t)((sum + samples / 2) / samples);
}

/* ---------------- TWI master, 100 kHz, polled with timeouts ---------------- */
#define TWI_TIMEOUT 20000U

void twi_init(void)
{
    TWSR = 0;                                            /* prescaler 1 */
    TWBR = (uint8_t)((F_CPU / 100000UL - 16UL) / 2UL);   /* 100 kHz */
    TWCR = _BV(TWEN);
}

static uint8_t twi_wait(void)
{
    uint16_t n = TWI_TIMEOUT;
    while (!(TWCR & _BV(TWINT)))
        if (--n == 0)
            return 0xFF;                                 /* bus timeout */
    return TW_STATUS;
}

static uint8_t twi_start(uint8_t addr_rw, uint8_t expect)
{
    TWCR = _BV(TWINT) | _BV(TWSTA) | _BV(TWEN);
    uint8_t s = twi_wait();
    if (s != TW_START && s != TW_REP_START)
        return s ? s : 0xFE;
    TWDR = addr_rw;
    TWCR = _BV(TWINT) | _BV(TWEN);
    s = twi_wait();
    return (s == expect) ? 0 : s;
}

static void twi_stop(void)
{
    TWCR = _BV(TWINT) | _BV(TWSTO) | _BV(TWEN);
}

static uint8_t twi_send(const uint8_t *data, uint8_t len)
{
    for (uint8_t i = 0; i < len; i++) {
        TWDR = data[i];
        TWCR = _BV(TWINT) | _BV(TWEN);
        uint8_t s = twi_wait();
        if (s != TW_MT_DATA_ACK)
            return s;
    }
    return 0;
}

uint8_t twi_write(uint8_t addr7, const uint8_t *data, uint8_t len)
{
    uint8_t s = twi_start((uint8_t)(addr7 << 1) | TW_WRITE, TW_MT_SLA_ACK);
    if (!s)
        s = twi_send(data, len);
    twi_stop();
    return s;
}

uint8_t twi_write_read(uint8_t addr7, const uint8_t *wdata, uint8_t wlen, uint8_t *rdata, uint8_t rlen)
{
    uint8_t s = twi_start((uint8_t)(addr7 << 1) | TW_WRITE, TW_MT_SLA_ACK);
    if (!s)
        s = twi_send(wdata, wlen);
    if (!s)
        s = twi_start((uint8_t)(addr7 << 1) | TW_READ, TW_MR_SLA_ACK);
    for (uint8_t i = 0; !s && i < rlen; i++) {
        uint8_t last = (i == rlen - 1);
        TWCR = (uint8_t)(_BV(TWINT) | _BV(TWEN) | (last ? 0 : _BV(TWEA)));
        uint8_t st = twi_wait();
        if (st != (last ? TW_MR_DATA_NACK : TW_MR_DATA_ACK))
            s = st;
        else
            rdata[i] = TWDR;
    }
    twi_stop();
    return s;
}
