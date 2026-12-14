from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import EMAIL_VERIFICATION_EXPIRE_HOURS
from app.core.security import (
    create_verification_token,
    hash_password,
    hash_verification_token,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import UserRegister
from app.services.email import send_verification_email


def register_user(db: Session, user_data: UserRegister) -> User:
    email = str(user_data.email).lower()

    existing_user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if existing_user:
        raise ValueError("An account with this email already exists")

    token = create_verification_token()

    new_user = User(
        full_name=user_data.full_name.strip(),
        email=email,
        hashed_password=hash_password(user_data.password),
        email_verified=False,
        verification_token_hash=hash_verification_token(token),
        verification_token_expires_at=(
            datetime.now(UTC)
            + timedelta(hours=EMAIL_VERIFICATION_EXPIRE_HOURS)
        ),
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    try:
        send_verification_email(
            email=new_user.email,
            full_name=new_user.full_name,
            token=token,
        )
    except Exception:
        # Keep the account so the user can request another email.
        raise RuntimeError(
            "Account created, but verification email could not be sent. "
            "Please request a new verification email."
        )

    return new_user


def verify_email_token(db: Session, token: str) -> bool:
    token_hash = hash_verification_token(token)

    user = (
        db.query(User)
        .filter(User.verification_token_hash == token_hash)
        .first()
    )

    if not user:
        return False

    if user.email_verified:
        return True

    expires_at = user.verification_token_expires_at

    if not expires_at:
        return False

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)

    if expires_at <= datetime.now(UTC):
        return False

    user.email_verified = True
    user.verification_token_hash = None
    user.verification_token_expires_at = None

    db.commit()

    return True


def resend_verification_email(db: Session, email: str) -> None:
    user = (
        db.query(User)
        .filter(User.email == email.lower())
        .first()
    )

    if not user or user.email_verified:
        return

    token = create_verification_token()

    user.verification_token_hash = hash_verification_token(token)
    user.verification_token_expires_at = (
        datetime.now(UTC)
        + timedelta(hours=EMAIL_VERIFICATION_EXPIRE_HOURS)
    )

    db.commit()

    send_verification_email(
        email=user.email,
        full_name=user.full_name,
        token=token,
    )


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    user = (
        db.query(User)
        .filter(User.email == email.lower())
        .first()
    )

    if not user:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    if not user.is_active or not user.email_verified:
        return None

    return user