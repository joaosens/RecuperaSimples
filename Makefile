.PHONY: fixtures test-backend build-frontend dev-backend dev-frontend up down

fixtures:
	backend/.venv/Scripts/python.exe scripts/generate_fiscal_fixtures.py

test-backend:
	cd backend && .venv/Scripts/pytest.exe -v

build-frontend:
	cd frontend && npx tsc --noEmit && npm run build

dev-backend:
	cd backend && .venv/Scripts/uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd frontend && npm run dev

up:
	docker compose up --build

down:
	docker compose down
