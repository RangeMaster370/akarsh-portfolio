# Builds the board simulator against simavr built from source (the Ubuntu 1.6 package reports the
# wrong TWI status after SLA+W, which master fixes). SIMAVR points to a simavr checkout built with
#   make -C simavr RELEASE=1 libsimavr
SIMAVR ?= $(HOME)/tools/simavr-src/simavr
BUILD ?= ../build
LIB := $(firstword $(wildcard $(SIMAVR)/simavr/obj-*/libsimavr.a))
CFLAGS = -O2 -Wall -Wextra -std=gnu11 -I$(SIMAVR)/simavr/sim
$(BUILD)/sibsim: sibsim.c $(LIB) | $(BUILD)
	$(CC) $(CFLAGS) $< -o $@ $(LIB) -lelf -lm
$(BUILD):
	mkdir -p $(BUILD)
