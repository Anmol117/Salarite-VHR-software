# Feature: salarite-vhr, Property derived from Requirement 1.5: Seed idempotency

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from hypothesis import given, settings
import hypothesis.strategies as st

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base
from models import User
from seed import run_seed


def make_in_memory_session():
    """Create a fresh in-memory SQLite session with all tables."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return Session()


@given(st.integers(min_value=1, max_value=10))
@settings(max_examples=100)
def test_seed_idempotency(num_calls: int) -> None:
    """
    For any number of calls to run_seed() on the same in-memory SQLite DB,
    the resulting user count SHALL remain exactly 2 (no duplicates).

    Validates: Requirement 1.5
    """
    db = make_in_memory_session()
    try:
        for _ in range(num_calls):
            run_seed(db)

        assert db.query(User).count() == 2
    finally:
        db.close()
