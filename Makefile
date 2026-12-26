VENV := .venv
BIN  := $(VENV)/bin

.DEFAULT_GOAL := help
.PHONY: help install test run clean

help:
	@echo "make install  create .venv and install dependencies"
	@echo "make test     run the tests"
	@echo "make run      start the function locally on :7071"
	@echo "make clean    delete .venv and caches"

$(BIN)/activate: requirements.txt requirements-dev.txt
	python3 -m venv $(VENV)
	$(BIN)/pip install -r requirements.txt -r requirements-dev.txt
	@touch $(BIN)/activate

install: $(BIN)/activate

test: install
	$(BIN)/pytest -v

run: install
	. $(BIN)/activate && func start

clean:
	rm -rf $(VENV) .pytest_cache __pycache__ tests/__pycache__