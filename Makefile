# Pipeline reproducible de punta a punta.
# Uso tipico:  make setup && make data && make warehouse && make train && make api
#
# El Makefile crea su propio entorno virtual (.venv) e instala ahi las
# dependencias, asi no dependes de como se llame "python" en tu sistema
# ni rompes los paquetes del sistema (PEP 668).

VENV    := .venv
PY      := $(VENV)/bin/python
PIP     := $(VENV)/bin/pip
UVICORN := $(VENV)/bin/uvicorn

.PHONY: setup data warehouse train api front all clean

# Crea el venv e instala dependencias (idempotente).
$(VENV)/bin/python:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

setup: $(VENV)/bin/python   ## Crea el venv e instala dependencias de Python
	@echo "✓ Entorno listo en $(VENV)"

data: setup            ## Descarga los CSV de Olist (requiere token de Kaggle)
	$(PY) pipeline/00_download_data.py

warehouse: setup       ## Construye el esquema estrella en DuckDB
	$(PY) pipeline/01_build_warehouse.py

train: setup           ## Entrena regresion + clasificacion (genera joblib + metrics)
	$(PY) pipeline/02_train_regression.py
	$(PY) pipeline/03_train_classification.py

api: setup             ## Levanta la API FastAPI en :8000
	$(UVICORN) api.main:app --reload --port 8000

front:                 ## Levanta el frontend React+Vite en :5173 (npm install la 1a vez)
	cd frontend && npm install && npm run dev

all: data warehouse train  ## Pipeline de datos completo (sin servidores)

clean:                 ## Borra warehouse y artefactos (conserva el venv)
	rm -f warehouse.duckdb warehouse.duckdb.wal
	rm -f pipeline/artifacts/*.joblib pipeline/artifacts/*.json
