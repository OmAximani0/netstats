.PHONY: all build clean load unload status start-dashboard run-demo vm-up vm-ssh vm-halt vm-destroy

all: build

build:
	@./scripts/build.sh

clean:
	@if [ -d kernel ]; then $(MAKE) -C kernel clean; fi
	@rm -f tools/netstats_cli

load:
	@./scripts/load.sh

unload:
	@./scripts/unload.sh

status:
	@./scripts/status.sh

start-dashboard:
	@./scripts/start-dashboard.sh

run-demo:
	@./scripts/run-demo.sh

vm-up:
	vagrant up --provider=virtualbox

vm-ssh:
	vagrant ssh

vm-halt:
	vagrant halt

vm-destroy:
	vagrant destroy
