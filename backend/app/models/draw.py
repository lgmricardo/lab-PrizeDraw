from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Draw(Base):
    __tablename__ = "draws"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lottery_id: Mapped[int] = mapped_column(Integer, ForeignKey("lotteries.id"), nullable=False, index=True)
    contest_number: Mapped[int] = mapped_column(Integer, nullable=False)
    draw_date: Mapped[date] = mapped_column(Date, nullable=False)
    numbers: Mapped[str] = mapped_column(String(200), nullable=False)  # "1,2,3,4,5,6" — comma-separated
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    lottery: Mapped["Lottery"] = relationship("Lottery", back_populates="draws")

    def get_numbers(self) -> list[int]:
        return [int(n) for n in self.numbers.split(",")]

    def set_numbers(self, nums: list[int]) -> None:
        self.numbers = ",".join(str(n) for n in sorted(nums))
