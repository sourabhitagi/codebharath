import sys
from pathlib import Path

import pytest
from sqlalchemy import select, func

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db, seed
from app.models import Department, Request, PastCase, HistoricalCase, User, Budget


@pytest.fixture
def engine(tmp_path):
    bind = db.make_engine("sqlite:///" + str(tmp_path / "fixture.db"))
    yield bind
    bind.dispose()


def test_seed(engine, monkeypatch):
    original = Path.read_text

    def guard(path, *args, **kwargs):
        assert path.name != "expected_outputs.json"
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", guard)
    counts = seed.seed(engine)
    assert counts == {m.__tablename__: n for m, n in seed.EXPECTED.items()}
    with engine.begin() as c:
        before = c.execute(select(PastCase.id).order_by(PastCase.case_id, PastCase.sequence)).all()
        assert c.scalar(select(func.count()).where(PastCase.owner_user_id.is_(None))) == 600
        assert c.scalar(select(func.count()).where(Request.status == "SUBMITTED",
            Request.amount.is_(None), Request.intent.is_(None), Request.confirmed_json.is_(None))) == 31
        assert c.scalar(select(User.delegate_id).where(User.id == "E10")) == "E11"
        c.execute(Department.__table__.update().where(Department.id == "D01").values(budget_remaining=1))
        c.execute(Request.__table__.update().where(Request.id == "R001").values(status="PARSED"))
    assert seed.seed(engine) == seed.seed(engine) == counts
    with engine.connect() as c:
        assert c.scalar(select(Department.budget_remaining).where(Department.id == "D01")) == 1
        assert c.scalar(select(Budget.budget_remaining).where(Budget.department_id == "D01")) == 380000
        assert c.scalar(select(Request.status).where(Request.id == "R001")) == "PARSED"
        assert before == c.execute(select(PastCase.id).order_by(PastCase.case_id, PastCase.sequence)).all()
        assert not c.exec_driver_sql("PRAGMA foreign_key_check").all()


def test_invalid_reference_rolls_back(engine, monkeypatch):
    data = seed.load(seed.config.DATA_DIR)
    data[HistoricalCase][-1]["vendor_id"] = "UNKNOWN"
    monkeypatch.setattr(seed, "load", lambda root: data)
    with pytest.raises(ValueError, match="Invalid references"):
        seed.seed(engine)
    with engine.connect() as c:
        for model in seed.EXPECTED:
            assert c.scalar(select(func.count()).select_from(model)) == 0


def test_existing_history_is_protected(engine):
    with engine.begin() as c:
        c.exec_driver_sql("CREATE TABLE past_cases(id INTEGER PRIMARY KEY, case_id, step, wait_hours, work_hours, outcome)")
        c.exec_driver_sql("INSERT INTO past_cases(id,case_id) VALUES(1,'legacy')")
    with pytest.raises(RuntimeError, match="Legacy history"):
        db.initialize(engine)
    with engine.connect() as c:
        assert c.exec_driver_sql("SELECT case_id FROM past_cases").scalar() == "legacy"