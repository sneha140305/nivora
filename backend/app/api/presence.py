from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import ConnectionRequest, User
from app.services.safety import is_blocked

router = APIRouter(prefix="/api/presence", tags=["Presence"])

ONLINE_THRESHOLD_SECONDS = 120


def get_accepted_connection(
    db: Session,
    current_user_id: int,
    other_user_id: int,
):
    return (
        db.query(ConnectionRequest)
        .filter(
            ConnectionRequest.status == "accepted",
            or_(
                and_(
                    ConnectionRequest.sender_id == current_user_id,
                    ConnectionRequest.receiver_id == other_user_id,
                ),
                and_(
                    ConnectionRequest.sender_id == other_user_id,
                    ConnectionRequest.receiver_id == current_user_id,
                ),
            ),
        )
        .first()
    )


def calculate_presence(last_seen_at: datetime | None):
    if last_seen_at is None:
        return False

    if last_seen_at.tzinfo is None:
        last_seen_at = last_seen_at.replace(tzinfo=UTC)

    elapsed = (datetime.now(UTC) - last_seen_at).total_seconds()

    return 0 <= elapsed <= ONLINE_THRESHOLD_SECONDS


@router.post("/heartbeat")
def update_heartbeat(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    current_user.last_seen_at = datetime.now(UTC)

    db.commit()

    return {
        "message": "Presence updated.",
        "last_seen_at": current_user.last_seen_at,
    }


@router.get("/{user_id}")
def get_user_presence(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot request your own presence.",
        )

    other_user = (
        db.query(User)
        .filter(User.id == user_id, User.is_active.is_(True))
        .first()
    )

    if not other_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if is_blocked(db, current_user.id, user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presence is unavailable for this user.",
        )

    connection = get_accepted_connection(db, current_user.id, user_id)

    if not connection:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Presence is visible only to accepted connections.",
        )

    return {
        "user_id": other_user.id,
        "is_online": calculate_presence(other_user.last_seen_at),
        "last_seen_at": other_user.last_seen_at,
    }