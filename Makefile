.PHONY: help setup install agents test test-zsh
help:
	@echo "make setup    Open Chrinux"
	@echo "make install  Install missing commands"
	@echo "make agents   Refresh enabled prompts"
	@echo "make test     Run smoke checks"
	@echo "make test-zsh Test the isolated Zsh installer"

setup:
	./chrinux-setup

install:
	./install.sh

agents:
	./setup-agents.sh

test:
	bash test.sh

test-zsh:
	bash test-zsh.sh
