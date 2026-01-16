import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

# Load environment variables
load_dotenv()

# Get database URL from environment
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./sql_app.db")

# Convert to Async URL
ASYNC_DATABASE_URL = DATABASE_URL
if "sqlite" in DATABASE_URL and "aiosqlite" not in DATABASE_URL:
    ASYNC_DATABASE_URL = DATABASE_URL.replace("sqlite://", "sqlite+aiosqlite://")
elif "postgresql" in DATABASE_URL and "asyncpg" not in DATABASE_URL:
    ASYNC_DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

# Create Async Engine
async_engine = create_async_engine(ASYNC_DATABASE_URL, echo=False, future=True)

# Create Async Session Factory
AsyncSessionLocal = sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False, autocommit=False, autoflush=False
)

# Base class for all models
Base = declarative_base()


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# Keep Sync Engine for initial seed/migrations if needed
sync_engine = create_engine(DATABASE_URL, echo=False)
SyncSessionLocal = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)


def init_db():
    """
    Initialize the database using Sync engine (easier for scripts).
    """
    from models import Conversation, Message, Order, Payment, Invoice  # noqa
    Base.metadata.create_all(bind=sync_engine)
    print("Database tables created successfully!")
