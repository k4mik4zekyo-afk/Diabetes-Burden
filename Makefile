PYTHON ?= python3

.PHONY: setup bronze silver gold analysis viz all test clean

setup:
	$(PYTHON) -m pip install -e ".[dev]"

bronze:
	$(PYTHON) -m pipeline.bronze

silver:
	$(PYTHON) -m pipeline.silver

gold:
	$(PYTHON) -m pipeline.gold

analysis:
	$(PYTHON) -m analysis

viz:
	$(PYTHON) -m viz

all: bronze silver gold analysis viz

test:
	$(PYTHON) -m pytest tests/ -v

clean:
	rm -rf data/bronze data/silver data/gold outputs/figures outputs/tables
	mkdir -p data/bronze data/silver data/gold outputs/figures outputs/tables
