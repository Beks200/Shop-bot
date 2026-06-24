"""
database/engine.py
-------------------
Создание async-движка SQLAlchemy и фабрики сессий.
Поддерживает и SQLite, и PostgreSQL — выбор зависит от DATABASE_URL в .env.
"""

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from bot.config import config
from bot.database.models import Base

# echo=False, чтобы не засорять консоль SQL-запросами (включите True для дебага)
engine = create_async_engine(config.DATABASE_URL, echo=False)

# Фабрика сессий, которую будем использовать через middleware в каждом хендлере
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    """Создаёт все таблицы в БД, если их ещё нет. Вызывается при старте бота."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
