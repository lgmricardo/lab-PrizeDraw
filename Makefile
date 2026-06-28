.PHONY: dev dev-backend dev-bff dev-frontend docker-up docker-down docker-build seed help

help:
	@echo "Comandos disponíveis:"
	@echo "  make dev          — inicia todos os serviços em modo desenvolvimento"
	@echo "  make dev-backend  — backend FastAPI (porta 8000)"
	@echo "  make dev-bff      — BFF NestJS (porta 3000)"
	@echo "  make dev-frontend — frontend Vite (porta 5173)"
	@echo "  make docker-up    — sobe stack completa via Docker Compose"
	@echo "  make docker-down  — para e remove containers"
	@echo "  make docker-build — reconstrói imagens sem cache"
	@echo "  make seed         — importa Mega-Sena.csv no banco de dados"

dev-backend:
	cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000

dev-bff:
	cd bff && npm run start:dev

dev-frontend:
	cd frontend && npm run dev

dev:
	@echo "Abra 3 terminais e execute:"
	@echo "  make dev-backend"
	@echo "  make dev-bff"
	@echo "  make dev-frontend"

docker-up:
	docker compose up --build -d
	@echo "Stack disponível em http://localhost"

docker-down:
	docker compose down

docker-build:
	docker compose build --no-cache

seed:
	cd backend && .venv/bin/python3 -c "\
import pandas as pd, sys; sys.path.insert(0, '.'); \
from app.database import SessionLocal; from app.models.draw import Draw; from app.models.lottery import Lottery; \
df = pd.read_csv('../data/Mega-Sena.csv', sep=';'); db = SessionLocal(); \
lottery = db.query(Lottery).filter(Lottery.id==1).first(); \
existing = set(r[0] for r in db.query(Draw.contest_number).filter(Draw.lottery_id==1).all()); \
imported = 0; \
[db.add(Draw(lottery_id=1, contest_number=int(row['Concurso']), draw_date=pd.to_datetime(row['Data do Sorteio'], dayfirst=True).date())) or db.query(Draw).filter(Draw.lottery_id==1, Draw.contest_number==int(row['Concurso'])).first().set_numbers(sorted([int(row[f'Bola{i}']) for i in range(1,7)])) for _, row in df.iterrows() if int(row['Concurso']) not in existing]; \
db.commit(); print(f'Total: {db.query(Draw).filter(Draw.lottery_id==1).count()} sorteios')"
