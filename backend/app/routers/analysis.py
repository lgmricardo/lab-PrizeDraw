from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analysis.advanced_models import advanced_models_analysis
from app.analysis.bayesian import bayesian_analysis
from app.analysis.descriptive import distribution_analysis, frequency_analysis, overview_analysis
from app.analysis.ml import ml_analysis
from app.analysis.pairs import pairs_analysis
from app.analysis.rules import rules_analysis
from app.analysis.statistical import statistical_tests
from app.analysis.timeseries import timeseries_analysis
from app.analysis.validation import validation_analysis
from app.database import get_db
from app.models.draw import Draw
from app.models.lottery import Lottery

router = APIRouter(prefix="/lotteries/{lottery_id}/analysis", tags=["analysis"])


def _get_lottery_and_draws(lottery_id: int, db: Session):
    lottery = db.query(Lottery).filter(Lottery.id == lottery_id).first()
    if not lottery:
        raise HTTPException(status_code=404, detail="Lottery not found")
    draws = db.query(Draw).filter(Draw.lottery_id == lottery_id).all()
    return lottery, draws


@router.get("/overview")
def get_overview(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return overview_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/frequency")
def get_frequency(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return frequency_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/distribution")
def get_distribution(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return distribution_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/pairs")
def get_pairs(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return pairs_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/statistical-tests")
def get_statistical_tests(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return statistical_tests(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/bayesian")
def get_bayesian(
    lottery_id: int,
    db: Session = Depends(get_db),
    prior_strength: float = Query(default=1.0, ge=0.1, le=20.0),
):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return bayesian_analysis(draws, lottery.total_numbers, lottery.numbers_drawn, prior_strength)


@router.get("/models")
def get_models(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return ml_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/validation")
def get_validation(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return validation_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/timeseries")
def get_timeseries(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return timeseries_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/advanced-models")
def get_advanced_models(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return advanced_models_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)


@router.get("/rules")
def get_rules(lottery_id: int, db: Session = Depends(get_db)):
    lottery, draws = _get_lottery_and_draws(lottery_id, db)
    return rules_analysis(draws, lottery.total_numbers, lottery.numbers_drawn)
