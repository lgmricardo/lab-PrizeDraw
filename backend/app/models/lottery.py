from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Lottery(Base):
    __tablename__ = "lotteries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    total_numbers: Mapped[int] = mapped_column(Integer, nullable=False)
    numbers_drawn: Mapped[int] = mapped_column(Integer, nullable=False)
    draws_per_week: Mapped[int] = mapped_column(Integer, default=2)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    draws: Mapped[list["Draw"]] = relationship("Draw", back_populates="lottery", cascade="all, delete-orphan")
