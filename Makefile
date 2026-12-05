# Lumen E2E — raccourcis
PY ?= python3

install:            ## Installe les dépendances et le navigateur
	$(PY) -m pip install -r requirements.txt
	$(PY) -m playwright install --with-deps chromium

app-v1:             ## Lance NovaShop v1 sur http://127.0.0.1:5001
	APP_VERSION=1 $(PY) sut/app.py

app-v2:             ## Lance NovaShop v2 (avec le bug injecté)
	APP_VERSION=2 INJECT_BUG=1 $(PY) sut/app.py

demo:               ## Pipeline complet hors ligne (réponses enregistrées)
	$(PY) -m aitest all --provider replay --model demo-cassettes

generate:           ## Génération ancrée avec le modèle configuré
	$(PY) -m aitest generate --run grounded

evaluate:
	$(PY) -m aitest evaluate --run grounded

heal:
	$(PY) -m aitest heal --run grounded

report:
	$(PY) -m aitest report --run grounded

test:               ## Tests unitaires du pipeline lui-même
	$(PY) -m pytest tests -q

.PHONY: install app-v1 app-v2 demo generate evaluate heal report test
