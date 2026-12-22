"""Connects to the database and creates its tables."""

from collections.abc import Iterator
from typing import Annotated, Any

from fastapi import Depends
from sqlalchemy import Engine, event
from sqlmodel import Session, SQLModel, create_engine

from daxbok import tables  # noqa: F401  (importing it registers the tables with SQLModel)

DATABASE_URL = "sqlite:///daxbok.db"  # a file in the folder you start the server from


def make_engine(url: str = DATABASE_URL) -> Engine:
    """Make an engine, which opens connections to the database when they're needed."""
    engine = create_engine(url)
    event.listen(engine, "connect", turn_on_foreign_keys)
    return engine


def turn_on_foreign_keys(connection: Any, _record: Any) -> None:
    """SQLite ignores foreign keys unless every new connection asks for them."""
    connection.execute("PRAGMA foreign_keys = ON")


def create_tables(engine: Engine) -> None:
    """Create any tables that don't exist yet. Existing tables and their data are left alone."""
    SQLModel.metadata.create_all(engine)


engine = make_engine()  # the one the server uses; tests make their own


def get_session() -> Iterator[Session]:
    """Open a session for one request, and close it when the request is done."""
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]  # an endpoint parameter that FastAPI fills in
