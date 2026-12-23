import pytest
from prometheus_client import CollectorRegistry

from app import create_app
from app.config import Config
from app.repository import InMemoryBudgetRepository


@pytest.fixture
def repo():
    return InMemoryBudgetRepository()


@pytest.fixture
def seeded(repo):
    """Repository with user 1 and category 1."""
    repo.add_user("alice")
    repo.add_category("food")
    return repo


@pytest.fixture
def client(seeded):
    config = Config(database_url=None, version="1.2.3", log_level="INFO")
    app = create_app(config, seeded, registry=CollectorRegistry())
    app.config["TESTING"] = True
    return app.test_client()
