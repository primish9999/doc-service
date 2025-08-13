import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import settings

DB_URL = f"sqlite:///{settings.SQLITE_PATH}"

engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def init_db():
    os.makedirs(os.path.dirname(settings.SQLITE_PATH) or ".", exist_ok=True)
    from app.db import models  # noqa
    Base.metadata.create_all(bind=engine)
