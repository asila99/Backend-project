from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

async_engine = create_async_engine(
    settings.database_url, pool_size=settings.db_pool_size, max_overflow=0
)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False)

worker_engine = create_engine(settings.database_url)
WorkerSessionLocal = sessionmaker(worker_engine)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with AsyncSessionLocal() as db:
        yield db
