from collections.abc import AsyncIterator

import uvicorn
from database import Base, get_db
from main import app
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

demo_engine = create_async_engine(
    "sqlite+aiosqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

DemoSessionLocal = async_sessionmaker(
    bind=demo_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def demo_get_db() -> AsyncIterator[AsyncSession]:
    async with DemoSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def demo_startup() -> None:
    async with demo_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


app.dependency_overrides[get_db] = demo_get_db
app.router.on_startup.clear()
app.router.on_startup.append(demo_startup)


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)
