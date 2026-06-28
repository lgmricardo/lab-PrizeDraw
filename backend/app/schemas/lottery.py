from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class LotteryCreate(BaseModel):
    name: str
    total_numbers: int
    numbers_drawn: int
    draws_per_week: int = 2

    @field_validator("total_numbers")
    @classmethod
    def total_must_be_positive(cls, v: int) -> int:
        if v < 1:
            raise ValueError("total_numbers must be >= 1")
        return v

    @field_validator("numbers_drawn")
    @classmethod
    def drawn_less_than_total(cls, v: int, info) -> int:
        total = info.data.get("total_numbers")
        if total and v >= total:
            raise ValueError("numbers_drawn must be less than total_numbers")
        return v


class LotteryRead(LotteryCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    draw_count: int = 0
