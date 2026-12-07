import os
import tempfile
from pathlib import Path

TEST_ROOT = Path(tempfile.mkdtemp(prefix="parascribe-tests-"))
os.environ["PARASCRIBE_ENV"] = "test"
os.environ["PARASCRIBE_DATA_DIR"] = str(TEST_ROOT / "data")
os.environ["PARASCRIBE_DATABASE_URL"] = (
    f"sqlite:///{(TEST_ROOT / 'test.db').as_posix()}"
)
os.environ["PARASCRIBE_TASKS_EAGER"] = "true"
os.environ["PARASCRIBE_TRANSCRIBER"] = "fake"

import app.models  # noqa: E402, F401
import pytest  # noqa: E402
from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client(reset_db):
    with TestClient(app) as test_client:
        yield test_client
