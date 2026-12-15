import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.session import get_db
from app.main import app


# Shared in-memory SQLite database for all test modules
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# Database setup for each test
@pytest.fixture(autouse=True)
def setup_test_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    yield

    Base.metadata.drop_all(bind=engine)


# Database session fixture
@pytest.fixture
def db_session():
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()


# FastAPI test client
@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


# Mock email delivery and capture verification tokens
@pytest.fixture
def verification_emails(monkeypatch):
    sent_emails = []

    def fake_send_verification_email(email, full_name, token):
        sent_emails.append({
            "email": email,
            "full_name": full_name,
            "token": token,
        })

    monkeypatch.setattr(
        "app.services.auth.send_verification_email",
        fake_send_verification_email,
    )

    return sent_emails

@pytest.fixture(autouse=True)
def mock_email_verification(request, monkeypatch):
    sent_emails = []

    def fake_send_verification_email(email, full_name, token):
        sent_emails.append({
            "email": email,
            "full_name": full_name,
            "token": token,
        })

        # Existing feature tests expect registration followed by login.
        # Preserve that behavior outside the dedicated auth tests.
        if request.module.__name__ != "test_auth":
            db = TestingSessionLocal()
            try:
                from app.models.user import User

                user = db.query(User).filter(User.email == email).first()

                if user:
                    user.email_verified = True
                    user.verification_token_hash = None
                    user.verification_token_expires_at = None
                    db.commit()
            finally:
                db.close()

    monkeypatch.setattr(
        "app.services.auth.send_verification_email",
        fake_send_verification_email,
    )

    return sent_emails

@pytest.fixture
def password_reset_emails(monkeypatch):
    sent_emails = []

    def fake_send_password_reset_email(email, full_name, token):
        sent_emails.append({
            "email": email,
            "full_name": full_name,
            "token": token,
        })

    monkeypatch.setattr(
        "app.services.auth.send_password_reset_email",
        fake_send_password_reset_email,
    )

    return sent_emails