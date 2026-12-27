import os
import tempfile
from pathlib import Path

# Set before the app is imported, so tests can never touch the real database
os.environ["DATABASE_URL"] = f"sqlite:///{Path(tempfile.mkdtemp()) / 'test.db'}"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import SessionLocal, engine
from app.load_seed import load
from app.main import app
from app.models import Base, Symptom


@pytest.fixture
def seeded():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    load()


@pytest.fixture
def client(seeded):
    return TestClient(app)


@pytest.fixture
def ids(seeded):
    with SessionLocal() as db:
        return {s.name: s.id for s in db.scalars(select(Symptom))}
