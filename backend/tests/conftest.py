import pytest
from sqlalchemy.orm import Session

from app.database import get_engine, get_session
from app.main import app


@pytest.fixture
def auth_db():
    with get_engine().connect() as connection, connection.begin() as transaction:
        def test_session():
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                yield session

        app.dependency_overrides[get_session] = test_session
        try:
            yield connection
        finally:
            app.dependency_overrides.pop(get_session)
            transaction.rollback()
