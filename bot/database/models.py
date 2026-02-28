from sqlalchemy import BigInteger, String, JSON, Column, Integer, DateTime
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import AsyncAttrs
from datetime import datetime

class Base(AsyncAttrs, DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False)
    username = Column(String, nullable=True)
    full_name = Column(String, nullable=True)
    joined_at = Column(DateTime, default=datetime.utcnow)

class Ad(Base):
    __tablename__ = 'ads'

    id = Column(Integer, primary_key=True)
    user_id = Column(BigInteger, nullable=False) # Telegram ID
    type = Column(String, nullable=False) # 'job' or 'service'
    content = Column(JSON, nullable=False) # Stores all ad details as JSON
    photo_id = Column(String, nullable=True) # Payment receipt
    status = Column(String, default='draft') # draft, pending_payment, pending_review, published, rejected
    tariff = Column(String, nullable=True) # Now just stores the Name or ID of the tariff
    created_at = Column(DateTime, default=datetime.utcnow)
    channel_message_id = Column(Integer, nullable=True)
    published_at = Column(DateTime, nullable=True)
    last_posted_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)

class Tariff(Base):
    __tablename__ = 'tariffs'

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    price = Column(BigInteger, nullable=False)
    description = Column(String, nullable=True)
    duration_days = Column(Integer, default=30)

