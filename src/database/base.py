import os

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


user = os.getenv("POSTGRES_USER", default="admin")
password = os.getenv("POSTGRES_PASSWORD", default="password")
host = os.getenv("POSTGRES_HOST", default="localhost")
db = os.getenv("POSTGRES_DB", default="moex")
port = os.getenv("POSTGRES_PORT", default=5432)

url = f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{db}"

engine = create_async_engine(url=url, echo=False, pool_pre_ping=True)

session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)
