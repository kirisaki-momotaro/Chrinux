.PHONY: help setup install agents sync test test-zsh tutorial-setup tutorial-drivers
help:
	@echo "make tutorial-setup    Install local video tools (large download)"
	@echo "make tutorial-drivers  Check NVIDIA drivers and show setup advice"
	@echo "make setup    Open Chrinux"
	@echo "make install  Install missing commands"
	@echo "make agents   Apply local prompts, agents and settings"
	@echo "make sync     Pull and apply shared definitions"
	@echo "make test     Run smoke checks"
	@echo "make test-zsh Test the isolated Zsh installer"

setup:
	./chrinux-setup

install:
	./install.sh

agents:
	./setup-agents.sh apply

sync:
	./setup-agents.sh pull

test:
	bash test.sh

test-zsh:
	bash test-zsh.sh

tutorial-setup:
	bash dependencies.sh tutorial
	bash setup-tutorial.sh

tutorial-drivers:
	bash setup-tutorial.sh drivers
