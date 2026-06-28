from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.draw import Draw
from app.models.lottery import Lottery
from app.schemas.lottery import LotteryCreate, LotteryRead

router = APIRouter(prefix="/lotteries", tags=["lotteries"])


@router.get("", response_model=list[LotteryRead])
def list_lotteries(db: Session = Depends(get_db)):
    lotteries = db.query(Lottery).all()
    result = []
    for lottery in lotteries:
        count = db.query(func.count(Draw.id)).filter(Draw.lottery_id == lottery.id).scalar()
        read = LotteryRead.model_validate(lottery)
        read.draw_count = count or 0
        result.append(read)
    return result


@router.post("", response_model=LotteryRead, status_code=201)
def create_lottery(payload: LotteryCreate, db: Session = Depends(get_db)):
    existing = db.query(Lottery).filter(Lottery.name == payload.name).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Lottery '{payload.name}' already exists")
    lottery = Lottery(**payload.model_dump())
    db.add(lottery)
    db.commit()
    db.refresh(lottery)
    read = LotteryRead.model_validate(lottery)
    read.draw_count = 0
    return read


@router.get("/{lottery_id}", response_model=LotteryRead)
def get_lottery(lottery_id: int, db: Session = Depends(get_db)):
    lottery = db.query(Lottery).filter(Lottery.id == lottery_id).first()
    if not lottery:
        raise HTTPException(status_code=404, detail="Lottery not found")
    count = db.query(func.count(Draw.id)).filter(Draw.lottery_id == lottery_id).scalar()
    read = LotteryRead.model_validate(lottery)
    read.draw_count = count or 0
    return read


@router.delete("/{lottery_id}", status_code=204)
def delete_lottery(lottery_id: int, db: Session = Depends(get_db)):
    lottery = db.query(Lottery).filter(Lottery.id == lottery_id).first()
    if not lottery:
        raise HTTPException(status_code=404, detail="Lottery not found")
    db.delete(lottery)
    db.commit()
