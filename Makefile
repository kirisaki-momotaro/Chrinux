.PHONY: help setup install agents test
help:
	@echo "make setup    Open Chrinux"
	@echo "make install  Install missing commands"
	@echo "make agents   Apply global preferences"
	@echo "make test     Run smoke checks"

setup:
	./chrinux-setup

install:
	./install.sh

agents:
	./setup-agents.sh

test:
	bash test.sh
