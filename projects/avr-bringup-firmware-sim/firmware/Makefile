MCU   = atmega328p
F_CPU = 8000000UL
CC    = avr-gcc
CFLAGS = -mmcu=$(MCU) -DF_CPU=$(F_CPU) -Os -std=c11 -Wall -Wextra -Werror -ffunction-sections -fdata-sections
LDFLAGS = -mmcu=$(MCU) -Wl,--gc-sections -lm
SRC = main.c hal.c convert.c
BUILD ?= ../build

all: $(BUILD)/sib_bringup.elf $(BUILD)/sib_bringup.hex

$(BUILD)/sib_bringup.elf: $(SRC) board.h convert.h hal.h | $(BUILD)
	$(CC) $(CFLAGS) $(SRC) -o $@ $(LDFLAGS)
	avr-size --format=avr --mcu=$(MCU) $@

$(BUILD)/sib_bringup.hex: $(BUILD)/sib_bringup.elf
	avr-objcopy -O ihex -R .eeprom $< $@

$(BUILD):
	mkdir -p $(BUILD)

clean:
	rm -rf $(BUILD)
