"""
Database connections: PostgreSQL (SQLAlchemy) + Neo4j.
"""
import os
import logging

from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import declarative_base, sessionmaker
from neo4j import GraphDatabase

logger = logging.getLogger(__name__)


# -- PostgreSQL --


def _get_env_or_raise(name: str, default: str = "") -> str:
    val = os.environ.get(name, default)
    if not val:
        logger.warning("%s is not set, using default (not safe for production)", name)
    return val


_PG_HOST = _get_env_or_raise("POSTGRES_SERVER", "localhost")
_PG_PORT = _get_env_or_raise("POSTGRES_PORT", "5432")
_PG_USER = _get_env_or_raise("POSTGRES_USER", "taixing")
_PG_PASS = _get_env_or_raise("POSTGRES_PASSWORD")
_PG_DB = _get_env_or_raise("POSTGRES_DB", "taixing")

if not _PG_PASS:
    logger.critical("POSTGRES_PASSWORD env var is empty! Using an obviously weak default for local dev only.")
    _PG_PASS = "change_me_in_production"

DATABASE_URL = f"postgresql://{_PG_USER}:{_PG_PASS}@{_PG_HOST}:{_PG_PORT}/{_PG_DB}"


engine = create_engine(DATABASE_URL, pool_size=10, max_overflow=20)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    Base.metadata.create_all(bind=engine)


# -- Neo4j --


_NEO4J_URI = _get_env_or_raise("NEO4J_URI", "bolt://localhost:7687")
_NEO4J_USER = _get_env_or_raise("NEO4J_USER", "neo4j")
_NEO4J_PW = _get_env_or_raise("NEO4J_PASSWORD")

if not _NEO4J_PW:
    logger.critical("NEO4J_PASSWORD env var is empty! Using an obviously weak default for local dev only.")
    _NEO4J_PW = "change_me_in_production"

neo4j_driver = GraphDatabase.driver(_NEO4J_URI, auth=(_NEO4J_USER, _NEO4J_PW))


def get_neo4j():
    with neo4j_driver.session() as session:
        yield session


def init_neo4j():
    ALLOWED_LABELS = {"Character", "Event", "Faction", "Location", "Timeline", "Lore"}
    with neo4j_driver.session() as session:
        for label in sorted(ALLOWED_LABELS):
            session.run(
                f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.name IS UNIQUE"
            )
            session.run(
                f"CREATE INDEX IF NOT EXISTS FOR (n:{label}) ON (n.name)"
            )


def close_neo4j():
    neo4j_driver.close()
