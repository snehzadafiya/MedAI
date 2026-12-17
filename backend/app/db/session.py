from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings

engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=8,
    max_overflow=8,
    hide_parameters=True,
    connect_args={"command_timeout": 30},
)
Session = async_sessionmaker(engine, expire_on_commit=False)


async def db():
    async with Session() as session:
        yield session
