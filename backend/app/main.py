import io
import os
import pathlib

import pandas as pd
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Draw, Lottery  # noqa: F401 — ensures models are registered before create_all
from app.routers import analysis, draws, health, lotteries

Base.metadata.create_all(bind=engine)

# Possible locations for the seed CSV (project root / docker data volume)
_CSV_CANDIDATES = [
    pathlib.Path(__file__).parent.parent.parent / "data" / "Mega-Sena.csv",
    pathlib.Path("/data/Mega-Sena.csv"),
]


def _auto_seed() -> None:
    """Import Mega-Sena CSV if DB has a lottery with 0 draws."""
    db = SessionLocal()
    try:
        lottery = db.query(Lottery).filter(Lottery.name == "Mega-Sena").first()
        if not lottery:
            return
        if db.query(Draw).filter(Draw.lottery_id == lottery.id).count() > 0:
            return
        csv_path = next((p for p in _CSV_CANDIDATES if p.exists()), None)
        if not csv_path:
            return
        content = csv_path.read_bytes()
        df = pd.read_csv(io.StringIO(content.decode("utf-8-sig")), sep=None, engine="python")
        df.columns = [c.strip().lower() for c in df.columns]
        contest_col = next((c for c in df.columns if c in ("concurso", "contest_number", "contest")), None)
        date_col = next((c for c in df.columns if c.startswith("data") or c in ("draw_date", "date")), None)
        number_cols = [c for c in df.columns if (c.startswith("bola") and c[4:].isdigit())]
        if not contest_col or not date_col or len(number_cols) < lottery.numbers_drawn:
            return
        number_cols = number_cols[: lottery.numbers_drawn]
        imported = 0
        for _, row in df.iterrows():
            try:
                contest_num = int(row[contest_col])
                draw_date = pd.to_datetime(row[date_col]).date()
                numbers = sorted(int(row[c]) for c in number_cols)
                if len(numbers) != lottery.numbers_drawn:
                    continue
                if any(n < 1 or n > lottery.total_numbers for n in numbers):
                    continue
                draw = Draw(lottery_id=lottery.id, contest_number=contest_num, draw_date=draw_date)
                draw.set_numbers(numbers)
                db.add(draw)
                imported += 1
            except Exception:
                continue
        db.commit()
        print(f"[seed] Auto-importados {imported} sorteios para '{lottery.name}'")
    finally:
        db.close()


_auto_seed()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Statistical analysis engine for lottery data.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(lotteries.router, prefix="/api/v1")
app.include_router(draws.router, prefix="/api/v1")
app.include_router(analysis.router, prefix="/api/v1")
