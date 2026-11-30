
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.entity import Entity


class EntityAlias(Base):
    __tablename__ = "entity_aliases"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    entity_id: Mapped[int] = mapped_column(
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
    )

    alias: Mapped[str] = mapped_column(String(255), nullable=False,index=True)

    entity: Mapped["Entity"] = relationship(back_populates="aliases")

    __table_args__ = (
        UniqueConstraint("entity_id", "alias", name="uq_entity_alias"),
    )
