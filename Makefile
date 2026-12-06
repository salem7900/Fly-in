VENV    := venv
PYTHON  ?= $(VENV)/bin/python3
PIP     := $(VENV)/bin/pip
MAIN    := main.py
MAP     ?= maps/easy/01_linear_path.txt
ARGS    ?=


MYPY_FLAGS := --warn-return-any --warn-unused-ignores \
	--ignore-missing-imports --disallow-untyped-defs \
	--check-untyped-defs

.PHONY: install run debug clean lint lint-strict

install:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install flake8 mypy pytest

run:
	$(PYTHON) $(MAIN) $(MAP) $(ARGS)

debug:
	$(PYTHON) -m pdb $(MAIN) $(MAP)

clean:
	find . -path ./$(VENV) -prune -o -type d -name "__pycache__" \
		-exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache

lint:
	$(PYTHON) -m flake8 . --exclude=venv,.venv
	$(PYTHON) -m mypy . $(MYPY_FLAGS)

lint-strict:
	$(PYTHON) -m flake8 . --exclude=venv,.venv
	$(PYTHON) -m mypy . --strict $(MYPY_FLAGS)
