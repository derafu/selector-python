.PHONY: install-dev lint typecheck test check build upload docs clean

# Python used to create the environment (the newest, 3.15):
# `make PYTHON=python3.15`.
PYTHON ?= python3

# Named "venv" because [tool.pyright] looks for the environment there.
VENV = venv
VENV_READY = $(VENV)/.installed

# Created on the first command and reinstalled when the dependencies
# change.
$(VENV_READY): pyproject.toml
	test -x $(VENV)/bin/python || $(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/python -m pip install -e .
	$(VENV)/bin/python -m pip install --group dev
	touch $(VENV_READY)

install-dev: $(VENV_READY)

lint: $(VENV_READY)
	$(VENV)/bin/ruff check .

# Both check against the venv interpreter, so each Python version (3.13 to
# 3.15 in CI) is checked with its own rules.
typecheck: $(VENV_READY)
	$(VENV)/bin/mypy
	$(VENV)/bin/pyright --pythonpath $(VENV)/bin/python

test: $(VENV_READY)
	$(VENV)/bin/pytest

check: lint typecheck test

# Builds the sdist and wheel in dist/ and checks them as PyPI would.
build: $(VENV_READY)
	rm -rf dist
	$(VENV)/bin/python -m build
	$(VENV)/bin/twine check --strict dist/*

# Publishes dist/ in PyPI (public). Credentials from ~/.pypirc or
# TWINE_USERNAME/TWINE_PASSWORD.
upload: build
	$(VENV)/bin/twine upload dist/*

# Builds the HTML documentation in docs/_build/html from scratch (so no
# cached or deleted page hides a problem); any warning (including unresolved
# references) fails the build.
docs: $(VENV_READY)
	rm -rf docs/_build
	$(VENV)/bin/sphinx-build -W --keep-going -n -b html docs docs/_build/html

clean:
	rm -rf .ruff_cache .mypy_cache .pytest_cache build dist src/*.egg-info docs/_build
	find . -type d -name __pycache__ -not -path './$(VENV)/*' -exec rm -rf {} +
