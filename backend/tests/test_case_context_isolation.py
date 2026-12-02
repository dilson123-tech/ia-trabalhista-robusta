"""Regressões H5: _case_context_filter deve ser fail-closed."""
import pytest
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.api.v1.routes.cases import _case_context_filter

Base = declarative_base()


class Item(Base):
    __tablename__ = "h5_items"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer, nullable=True)
    case_id = Column(Integer, nullable=True)
    name = Column(String)


class NoCaseColumn(Base):
    __tablename__ = "h5_no_case"
    id = Column(Integer, primary_key=True)
    tenant_id = Column(Integer)


@pytest.fixture()
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    session.add_all(
        [
            Item(tenant_id=1, case_id=10, name="t1c10"),
            Item(tenant_id=1, case_id=11, name="t1c11"),
            Item(tenant_id=2, case_id=10, name="t2c10"),
            Item(tenant_id=None, case_id=None, name="orphan"),
            NoCaseColumn(tenant_id=1),
        ]
    )
    session.commit()
    yield session
    session.close()
    engine.dispose()


def _names(db, tenant_id, case_id):
    q = db.query(Item)
    q = _case_context_filter(q, Item, "tenant_id", tenant_id)
    q = _case_context_filter(q, Item, "case_id", case_id)
    return sorted(r.name for r in q.all())


def test_legitimate_query_preserved(db):
    assert _names(db, 1, 10) == ["t1c10"]


def test_isolation_between_cases(db):
    assert _names(db, 1, 11) == ["t1c11"]
    assert "t1c11" not in _names(db, 1, 10)


def test_isolation_between_tenants(db):
    assert _names(db, 2, 10) == ["t2c10"]
    assert _names(db, 3, 10) == []


def test_missing_column_fails_closed(db):
    q = _case_context_filter(db.query(NoCaseColumn), NoCaseColumn, "case_id", 10)
    assert q.all() == []


def test_missing_column_does_not_return_rows_even_with_data(db):
    assert db.query(NoCaseColumn).count() == 1
    q = _case_context_filter(db.query(NoCaseColumn), NoCaseColumn, "nonexistent", 1)
    assert q.all() == []


@pytest.mark.parametrize("attr", ["tenant_id", "case_id"])
def test_null_identifier_fails_closed(db, attr):
    q = _case_context_filter(db.query(Item), Item, attr, None)
    assert q.all() == []


def test_null_identifier_does_not_match_null_rows(db):
    assert _names(db, None, None) == []
    assert _names(db, 1, None) == []
    assert _names(db, None, 10) == []
