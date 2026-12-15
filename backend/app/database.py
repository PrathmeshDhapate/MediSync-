import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine,Column,Table
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

# Load environment variables
env_path = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(env_path)

DATABASE_URL = os.getenv("DATABASE_URL")

# ParadeDB connection for BM25 retrieval
PARADEDB_URL = os.getenv("PARADEDB_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured")

if not PARADEDB_URL:
    raise RuntimeError("PARADEDB_URL is not configured")

# Create database engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

# Create session factory
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)

paradedb_engine = create_engine(
    PARADEDB_URL,
    pool_pre_ping=True,
)

ParadeDBSessionLocal = sessionmaker(
    bind=paradedb_engine,
    autoflush=False,
    autocommit=False,
)

# Base class for all database models
class Base(DeclarativeBase):
    pass

# External Supabase Auth table reference.
# SQLAlchemy needs this to resolve foreign keys.
auth_users = Table(
    "users",
    Base.metadata,
    Column("id", PG_UUID(as_uuid=True), primary_key=True),
    schema="auth",
)
