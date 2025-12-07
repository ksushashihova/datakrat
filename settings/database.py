from datetime import datetime
from typing import Self

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import (
    AsyncAttrs,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    class_mapper,
    declared_attr,
    mapped_column,
)

from settings.config import settings

DATABASE_URL = settings.get_async_db_url()

engine = create_async_engine(url=DATABASE_URL)
session_maker = async_sessionmaker(engine, expire_on_commit=False)


def connection(method):
    async def wrapper(*args, **kwargs):
        async with session_maker() as session:
            try:
                return await method(*args, session=session, **kwargs)
            except Exception as e:
                await session.rollback()
                raise e
            finally:
                await session.close()

    return wrapper


class Base(DeclarativeBase, AsyncAttrs):
    __abstract__ = True

    
    create_at: Mapped[datetime] = mapped_column(default=func.now())

    @declared_attr.directive
    def __tablename__(cls) -> str:
        return cls.__name__.lower() + "s"

    @classmethod
    @connection
    async def get(cls, session: AsyncSession = None, **creterias) -> None | Self:
        creterias.pop("session", None)
        query = select(cls).filter_by(**creterias)
        rows = await session.execute(query)
        return rows.scalar_one_or_none()

    @classmethod
    @connection
    async def get_all_by_creterias(
        cls, session: AsyncSession = None, **creterias
    ) -> list[Self]:
        query = select(cls).filter_by(**creterias)
        rows = await session.execute(query)
        return rows.scalars().all()

    @classmethod
    @connection
    async def get_all(cls, session: AsyncSession = None) -> list[Self]:
        query = select(cls)
        rows = await session.execute(query)
        return rows.scalars().all()

    @classmethod
    @connection
    async def create(cls, session: AsyncSession = None, **data) -> Self:
        new_row = cls(**data)
        session.add(new_row)
        await session.commit()
        return new_row

    @classmethod
    @connection
    async def create_many(
        cls, datas: list[dict], session: AsyncSession = None
    ) -> list[Self]:
        new_rows = [cls(**data) for data in datas]
        session.add_all(new_rows)
        await session.commit()
        return new_rows

    @classmethod
    @connection
    async def update(cls, user_id: int, session: AsyncSession = None, **data) -> Self:
        query = select(cls).where(cls.user_id == user_id)
        rows = await session.execute(query)
        concrete_row = rows.scalar_one_or_none()

        if not concrete_row:
            raise ValueError(
                f"Данные с таким id в таблице {cls.__tablename__} не найдены"
            )

        for key, value in data.items():
            if key not in concrete_row.__dict__:
                raise ValueError(f'Колонки "{key}" нету в таблице {cls.__tablename__}')
            if getattr(concrete_row, key) != value:
                setattr(concrete_row, key, value)

        await session.commit()
        return concrete_row

    @classmethod
    @connection
    async def delete(cls, id: int, session: AsyncSession = None) -> bool:
        query = select(cls).where(cls.id == id)
        rows = await session.execute(query)
        row = rows.unique().scalar_one_or_none()

        if row:
            await session.delete(row)
            await session.commit()
            return True
        return False

    def to_dict(self) -> dict:
        columns = class_mapper(self.__class__).columns
        return {column.key: getattr(self, column.key) for column in columns}

