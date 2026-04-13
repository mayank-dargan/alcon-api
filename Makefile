.PHONY: install start dev clean spec

VENV = .venv/bin

install: ## Install project in editable mode
	$(VENV)/pip install -e .

start: ## Start the server (like npm start)
	$(VENV)/start

dev: ## Start with reload (same as start, explicit)
	$(VENV)/uvicorn app.main:app --reload

spec: ## Generate openapi.json for Postman import
	$(VENV)/python -c "import json; from app.main import app; s=app.openapi(); s['servers']=[{'url':'http://localhost:8000','description':'Local'}]; json.dump(s,open('openapi.json','w'),indent=2); print('Generated openapi.json')"

clean: ## Remove build artifacts
	rm -rf __pycache__ app/__pycache__ *.egg-info dist build openapi.json