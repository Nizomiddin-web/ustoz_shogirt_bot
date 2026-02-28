from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select
from bot.database.models import Base, Tariff

DATABASE_URL = "sqlite+aiosqlite:///bot.db"

engine = create_async_engine(DATABASE_URL, echo=True)
async_session = async_sessionmaker(engine, expire_on_commit=False)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed initial tariffs
    async with async_session() as session:
        result = await session.execute(select(Tariff))
        tariffs = result.scalars().all()
        
        if not tariffs:
            initial_tariffs = [
                Tariff(name="Standart", price=50000, description="Kanalda 1 marta e'lon qilinadi"),
                Tariff(name="Premium", price=100000, description="Kanalda + 3 kun pin"),
                Tariff(name="VIP", price=200000, description="Kanalda + Pin + Qayta e'lon")
            ]
            session.add_all(initial_tariffs)
            await session.commit()

