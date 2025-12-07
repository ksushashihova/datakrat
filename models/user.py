from sqlalchemy import BigInteger, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.ref import Ref
from settings.database import Base, connection


class User(Base):
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    user_name: Mapped[str | None]
    discount_chanel: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    discount_ref: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    ref: Mapped["Ref"] = relationship(
        "Ref", back_populates="user", uselist=False, lazy="joined"
    )

    @classmethod
    @connection
    async def change_discount(
        cls,
        uid: int,
        action: str,
        count: int,
        x: str,
        session: AsyncSession = None,
    ):
        query = select(cls).filter(cls.user_id == uid)
        rows = await session.execute(query)
        concrete_row = rows.scalar_one_or_none()
        if x == "chanel":
            if action == "add":
                concrete_row.discount_chanel += count
            else:
                concrete_row.discount_chanel -= count
        elif x == "ref":
            if action == "add":
                concrete_row.discount_ref += count
            else:
                concrete_row.discount_ref -= count
        else:
            return
        await session.commit()
        return True

    @classmethod
    @connection
    async def add(
        cls,
        user_id: int,
        user_name: str = None,
        discount_chanel: int = 0,
        discount_ref: int = 0,
        referrer_id: int = None,
        session: AsyncSession = None,
    ) -> dict[str, int]:
        """Этот метод создает нового пользователя в базе данных.

        Args:
            user_id (str): tg id пользователя
            session (AsyncSession, optional): db session. Defaults to None.

        Returns:
            User: новый созданный пользователь

        """
        existed_row = await session.execute(select(cls).where(cls.user_id == user_id))
        user = existed_row.scalars().first()
        if user:
            return user

        new_user = User(user_id=user_id, user_name=user_name)

        session.add(new_user)
        await session.flush()  # Промежуточный шаг для получения user.id без коммита

        profile = Ref(
            user_id=new_user.user_id,
            referrer_id=referrer_id,
        )

        session.add(profile)
        await session.commit()
        print(
            f"Создан пользователь с ID {new_user.user_id}и ему присвоен реферал с ID {profile.id}"
        )

        return {"user_id": new_user.user_id, "profile_id": profile.id}

    @classmethod
    @connection
    async def get_by_discount(cls, user_id: int, session: AsyncSession = None):
        rows = await session.execute(select(cls).where(cls.user_id == user_id))
        obj = rows.scalars().first()
        return obj.discount_chanel

    @classmethod
    @connection
    async def get_field(cls, user_id: int, field: str, session: AsyncSession = None):
        x = select(getattr(cls, field)).where(cls.user_id == user_id)
        result = await session.execute(x)
        return result.scalar_one_or_none()
