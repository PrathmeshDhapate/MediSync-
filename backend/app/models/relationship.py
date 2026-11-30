
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.entity import Entity
    from app.models.relationship_evidence import RelationshipEvidence


class Relationship(Base):
    __tablename__ = "relationships"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    source_entity_id: Mapped[int] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
    )

    target_entity_id: Mapped[int] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
        index = True
    )

    predicate: Mapped[str] = mapped_column(String(100), nullable=False)

    source_entity: Mapped["Entity"] = relationship(
        foreign_keys=[source_entity_id],
        back_populates="outgoing_relationships",
    )

    target_entity: Mapped["Entity"] = relationship(
        foreign_keys=[target_entity_id],
        back_populates="incoming_relationships",
    )

    evidence: Mapped[list["RelationshipEvidence"]] = relationship(
        back_populates="relationship",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "source_entity_id",
            "predicate",
            "target_entity_id",
            name="uq_entity_relationship",
        ),
    )
