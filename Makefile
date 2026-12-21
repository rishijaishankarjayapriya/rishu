# Rishu developer shortcuts. Core is standard-library Python; no install step.
PYTHON ?= python3
PORT ?= 8000
API_PORT ?= 8765

.PHONY: help test demo serve api lint cap-sync android clean

help:
	@echo "make test      - run the offline unittest suite"
	@echo "make demo      - run the CLI demo (offline mock provider)"
	@echo "make serve     - serve the web PWA on http://localhost:$(PORT)"
	@echo "make api       - run the local API on port $(API_PORT)"
	@echo "make lint      - byte-compile check (no extra deps)"
	@echo "make cap-sync  - sync web/ into the Capacitor Android project"
	@echo "make android   - sync and open Android Studio"

test:
	$(PYTHON) -m unittest discover -s tests -v

demo:
	$(PYTHON) -m rishu.cli

serve:
	$(PYTHON) -m http.server $(PORT) --directory web

api:
	RISHU_PORT=$(API_PORT) $(PYTHON) -m rishu.api

lint:
	$(PYTHON) -m compileall -q rishu tests

cap-sync:
	npx cap sync android

android:
	npx cap sync android && npx cap open android

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
