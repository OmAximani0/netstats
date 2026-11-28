# Kbuild Makefile for NetStats Kernel Module

obj-m += netstats.o
netstats-y := netstats_main.o netstats_device.o netstats_stats.o netstats_netfilter.o netstats_timer.o

ccflags-y := -I$(src)/../include -Wall -Wno-unused-parameter

KDIR ?= /lib/modules/$(shell uname -r)/build
PWD  := $(shell pwd)

default:
	$(MAKE) -C $(KDIR) M=$(PWD) modules

clean:
	$(MAKE) -C $(KDIR) M=$(PWD) clean
