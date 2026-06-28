import io
from datetime import date

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.draw import Draw
from app.models.lottery import Lottery
from app.schemas.draw import DrawCreate, DrawImportResult, DrawRead

router = APIRouter(prefix="/lotteries/{lottery_id}/draws", tags=["draws"])


def _get_lottery_or_404(lottery_id: int, db: Session) -> Lottery:
    lottery = db.query(Lottery).filter(Lottery.id == lottery_id).first()
    if not lottery:
        raise HTTPException(status_code=404, detail="Lottery not found")
    return lottery


@router.get("", response_model=list[DrawRead])
def list_draws(
    lottery_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    _get_lottery_or_404(lottery_id, db)
    draws = (
        db.query(Draw)
        .filter(Draw.lottery_id == lottery_id)
        .order_by(Draw.contest_number.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [DrawRead.from_orm_with_numbers(d) for d in draws]


@router.post("", response_model=DrawRead, status_code=201)
def create_draw(lottery_id: int, payload: DrawCreate, db: Session = Depends(get_db)):
    lottery = _get_lottery_or_404(lottery_id, db)

    if len(payload.numbers) != lottery.numbers_drawn:
        raise HTTPException(
            status_code=422,
            detail=f"Expected {lottery.numbers_drawn} numbers, got {len(payload.numbers)}",
        )
    invalid = [n for n in payload.numbers if n < 1 or n > lottery.total_numbers]
    if invalid:
        raise HTTPException(status_code=422, detail=f"Numbers out of range: {invalid}")

    existing = db.query(Draw).filter(Draw.lottery_id == lottery_id, Draw.contest_number == payload.contest_number).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Contest #{payload.contest_number} already exists")

    draw = Draw(
        lottery_id=lottery_id,
        contest_number=payload.contest_number,
        draw_date=payload.draw_date,
    )
    draw.set_numbers(payload.numbers)
    db.add(draw)
    db.commit()
    db.refresh(draw)
    return DrawRead.from_orm_with_numbers(draw)


@router.post("/import", response_model=DrawImportResult)
async def import_draws_csv(lottery_id: int, file: UploadFile, db: Session = Depends(get_db)):
    """
    Importa sorteios via CSV. Colunas esperadas:
      contest_number, draw_date, n1, n2, n3, n4, n5, n6 [, n7 ...]
    ou
      concurso, data, bola1, bola2, ...

    A função é tolerante: detecta colunas de número por prefixo (n, bola, dezena).
    """
    lottery = _get_lottery_or_404(lottery_id, db)

    content = await file.read()
    try:
        df = pd.read_csv(io.StringIO(content.decode("utf-8-sig")), sep=None, engine="python")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {e}")

    df.columns = [c.strip().lower() for c in df.columns]

    contest_col = next((c for c in df.columns if c in ("concurso", "contest_number", "contest")), None)
    # Accept "data do sorteio" (Caixa official), "data", "draw_date", "date"
    date_col = next((c for c in df.columns if c.startswith("data") or c in ("draw_date", "date")), None)
    number_cols = [c for c in df.columns if any(c.startswith(p) for p in ("n", "bola", "dezena")) and c[1:].isdigit() or c[1:].lstrip("bola").lstrip("dezena").isdigit()]

    # Fallback: detect number columns as those not matching known metadata cols
    if not number_cols:
        meta_cols = {contest_col, date_col}
        number_cols = [c for c in df.columns if c not in meta_cols]

    number_cols = number_cols[: lottery.numbers_drawn]

    if not contest_col or not date_col or len(number_cols) < lottery.numbers_drawn:
        raise HTTPException(
            status_code=422,
            detail=f"CSV must have contest, date, and {lottery.numbers_drawn} number columns. Found: {list(df.columns)}",
        )

    imported = 0
    skipped = 0
    errors: list[str] = []

    for _, row in df.iterrows():
        try:
            contest_num = int(row[contest_col])
            draw_date = pd.to_datetime(row[date_col]).date()
            numbers = sorted(int(row[c]) for c in number_cols)

            if len(numbers) != lottery.numbers_drawn:
                errors.append(f"Row {contest_num}: expected {lottery.numbers_drawn} numbers")
                continue
            invalid = [n for n in numbers if n < 1 or n > lottery.total_numbers]
            if invalid:
                errors.append(f"Row {contest_num}: numbers out of range {invalid}")
                continue

            existing = db.query(Draw).filter(Draw.lottery_id == lottery_id, Draw.contest_number == contest_num).first()
            if existing:
                skipped += 1
                continue

            draw = Draw(lottery_id=lottery_id, contest_number=contest_num, draw_date=draw_date)
            draw.set_numbers(numbers)
            db.add(draw)
            imported += 1

        except Exception as e:
            errors.append(f"Row error: {e}")

    db.commit()
    return DrawImportResult(imported=imported, skipped=skipped, errors=errors[:50])


@router.delete("/{draw_id}", status_code=204)
def delete_draw(lottery_id: int, draw_id: int, db: Session = Depends(get_db)):
    _get_lottery_or_404(lottery_id, db)
    draw = db.query(Draw).filter(Draw.id == draw_id, Draw.lottery_id == lottery_id).first()
    if not draw:
        raise HTTPException(status_code=404, detail="Draw not found")
    db.delete(draw)
    db.commit()
