
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Integer,
    String,
    Text,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from .paper_chunk import PaperChunk


class Paper(Base):
    __tablename__ = "papers"

    __table_args__ = (
        UniqueConstraint("pmcid", name="uq_papers_pmcid"),
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    title: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    abstract: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    doi: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )

    pmid: Mapped[str | None] = mapped_column(
        String(20), unique=True, nullable=True
    )

    pmcid: Mapped[str | None] = mapped_column(
        String(30), nullable=True
    )

    journal: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    publication_date: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )

    source_url: Mapped[str | None] = mapped_column(
        String(2048), nullable=True
    )

    source_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="manual"
    )

    license_type: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    license_url: Mapped[str | None] = mapped_column(
        String(2048), nullable=True
    )

    license_source: Mapped[str | None] = mapped_column(
        String(100), nullable=True
    )

    license_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )

    redistribution_allowed: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        default=None,
    )

    full_text_available: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    chunks: Mapped[list["PaperChunk"]] = relationship(
        back_populates="paper",
        cascade="all, delete-orphan",
    )
