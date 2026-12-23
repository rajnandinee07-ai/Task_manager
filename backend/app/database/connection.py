
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker
import os 

# --------------------------------------------------
# ENVIRONMENT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is missing. Check the project's root .env file."
    )


# --------------------------------------------------
# DATABASE URL CONFIGURATION
# --------------------------------------------------

database_url = make_url(DATABASE_URL)

if database_url.drivername != "postgresql":
    raise RuntimeError(
        "DATABASE_URL must use the PostgreSQL scheme."
    )

database_url = database_url.set(
    drivername="postgresql+psycopg"
)


# --------------------------------------------------
# SQLALCHEMY ENGINE
# --------------------------------------------------

engine = create_engine(
    database_url,
    pool_pre_ping=True,
    connect_args={
        "connect_timeout": 10,
    },
)


# --------------------------------------------------
# DATABASE SESSION
# --------------------------------------------------

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


# --------------------------------------------------
# DECLARATIVE BASE
# --------------------------------------------------

class Base(DeclarativeBase):
    pass
