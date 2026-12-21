from typing import TYPE_CHECKING, Optional
from backend.app.database import Base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Enum as SQLEnum, ForeignKey, UniqueConstraint
from backend.app.utils.enums import Genre
from datetime import datetime
from sqlalchemy.sql import func


if TYPE_CHECKING:  # Conditional import for Pylance type-checking
    from backend.app.models.user import User    


class Favorite(Base):
    """SQLAlchemy model for a favorited lyric."""

    __tablename__ = "favorites"

    id: Mapped[int] = mapped_column(primary_key=True)
    chunk_id: Mapped[str] = mapped_column(nullable=False)
    artist: Mapped[str] = mapped_column(String(100), nullable=False)
    song_title: Mapped[str] = mapped_column(String(100), nullable=False)
    genre: Mapped[Genre] = mapped_column(SQLEnum(Genre), nullable=False)
    lyric: Mapped[str] = mapped_column(String(1000), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(2000), nullable=True, default=None)    
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())  # server_default sets the timestamp when the table row is created; onupdate updates the timestamp when the row is updated

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))  # Relationship to Users
    user: Mapped["User"] = relationship(back_populates="favorites")

    __table_args__ = (  # Combination of user_id and chunk_id constitute uniqueness constraint
        UniqueConstraint("user_id", "chunk_id", name="unique_user_favorite"),
    )