from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, field_validator


class DrawCreate(BaseModel):
    contest_number: int
    draw_date: date
    numbers: list[int]

    @field_validator("numbers")
    @classmethod
    def numbers_must_be_sorted_unique(cls, v: list[int]) -> list[int]:
        if len(v) != len(set(v)):
            raise ValueError("numbers must be unique")
        return sorted(v)


class DrawRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lottery_id: int
    contest_number: int
    draw_date: date
    numbers: list[int]
    created_at: datetime

    @classmethod
    def from_orm_with_numbers(cls, draw) -> "DrawRead":
        return cls(
            id=draw.id,
            lottery_id=draw.lottery_id,
            contest_number=draw.contest_number,
            draw_date=draw.draw_date,
            numbers=draw.get_numbers(),
            created_at=draw.created_at,
        )


class DrawImportResult(BaseModel):
    imported: int
    skipped: int
    errors: list[str]
