from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from settings.database import Base


class Ref(Base):
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    referrer_id: Mapped[str | None] = mapped_column(String)

    user: Mapped["User"] = relationship(
        "User",
        back_populates="ref",
        uselist=False,
    )
