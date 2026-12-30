import os
import time
import uuid
from contextlib import contextmanager
from contextvars import ContextVar

from sqlalchemy import JSON, String, create_engine, select, text
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm import DeclarativeBase, Session, mapped_column

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///lifelink.db"))
pg = engine.dialect.name == "postgresql"
session_engine = ContextVar("session_engine", default=None)


class Base(DeclarativeBase):
    pass


class Record(Base):
    __abstract__ = True
    id = mapped_column(String, primary_key=True)
    data = mapped_column(MutableDict.as_mutable(JSON), nullable=False)


class User(Record):
    __tablename__ = "accounts"


class Unit(Record):
    __tablename__ = "units"


class Case(Record):
    __tablename__ = "requests"


class Alert(Record):
    __tablename__ = "invitations"


class Event(Record):
    __tablename__ = "events"


class Report(Record):
    __tablename__ = "forecasts"


def init():
    with engine.begin() as c:
        if pg:
            c.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        Base.metadata.create_all(c)


@contextmanager
def transaction(write=True):
    with Session(session_engine.get() or engine) as s, s.begin():
        # All allocation, refresh and expiry writers share this transaction lock.
        if write:
            s.execute(
                text(
                    "SELECT pg_advisory_xact_lock(637812)" if pg else "BEGIN IMMEDIATE"
                )
            )
        elif pg:
            s.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        else:
            s.execute(text("BEGIN"))
        yield s


def add(s, model, **fields):
    key = uuid.uuid4().hex
    row = model(id=key, data=dict(id=key, created=int(time.time()), **fields))
    s.add(row)
    s.info.setdefault("refs", []).append(row)
    s.flush()
    return row.data


def rows(s, model):
    items = list(s.scalars(select(model)))
    s.info.setdefault("refs", []).extend(items)
    return [x.data for x in items]


def event(s, actor, action, target):
    add(s, Event, actor=actor, action=action, target=target)
