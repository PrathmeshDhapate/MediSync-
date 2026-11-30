
from sqlalchemy import Float, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.relationship import Relationship


class RelationshipEvidence(Base):
    __tablename__ = "relationship_evidence"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    relationship_id: Mapped[int] = mapped_column(
        ForeignKey("relationships.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    chunk_id: Mapped[int] = mapped_column(
        ForeignKey("paper_chunks.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    evidence_text: Mapped[str] = mapped_column(Text, nullable=False)

    extraction_confidence: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    relationship: Mapped["Relationship"] = relationship(
        back_populates="evidence"
    )
