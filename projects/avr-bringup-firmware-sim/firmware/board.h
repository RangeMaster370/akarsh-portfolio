/* SIB-1 board definitions (see the KiCad project): ATmega328P, internal 8 MHz RC, AVCC = 3.3 V */
#ifndef BOARD_H
#define BOARD_H
#define BOARD_AVCC_MV       3300UL
#define ADC_CH_NTC          0       /* PC0/ADC0 <- Sallen-Key buffered NTC divider */
#define ADC_CH_VMON         1       /* PC1/ADC1 <- VIN / 3 (20k / 10k) */
#define VMON_RATIO          3UL
#define TMP102_ADDR         0x48
#define EEPROM_ADDR         0x50
#define STATUS_LED_DDR      DDRB
#define STATUS_LED_PORT     PORTB
#define STATUS_LED_BIT      0       /* PB0 */
#define UART_BAUD           38400UL
#endif
