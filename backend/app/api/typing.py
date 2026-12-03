from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models import ConnectionRequest, TypingStatus, User
from app.services.safety import is_blocked

router = APIRouter(prefix="/api/messages", tags=["Typing Indicators"])

TYPING_TIMEOUT_SECONDS = 5


def verify_typing_access(
    db: Session,
    current_user_id: int,
    other_user_id: int,
):
    if current_user_id == other_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid conversation.",
        )

    if is_blocked(db, current_user_id, other_user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Typing status is unavailable.",
        )

    connection = (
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

    if not connection:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Typing status is available only to accepted connections.",
        )

    other_user = (
        db.query(User)
        .filter(
            User.id == other_user_id,
            User.is_active.is_(True),
        )
        .first()
    )

    if not other_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )


@router.post(
    "/chat/{user_id}/typing",
    status_code=status.HTTP_200_OK,
)
def update_typing_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_typing_access(db, current_user.id, user_id)

    typing_status = (
        db.query(TypingStatus)
        .filter(
            TypingStatus.sender_id == current_user.id,
            TypingStatus.recipient_id == user_id,
        )
        .first()
    )

    if typing_status:
        typing_status.updated_at = datetime.now(UTC)
    else:
        typing_status = TypingStatus(
            sender_id=current_user.id,
            recipient_id=user_id,
            updated_at=datetime.now(UTC),
        )
        db.add(typing_status)

    db.commit()

    return {"message": "Typing status updated."}


@router.delete(
    "/chat/{user_id}/typing",
    status_code=status.HTTP_200_OK,
)
def stop_typing(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_typing_access(db, current_user.id, user_id)

    typing_status = (
        db.query(TypingStatus)
        .filter(
            TypingStatus.sender_id == current_user.id,
            TypingStatus.recipient_id == user_id,
        )
        .first()
    )

    if typing_status:
        db.delete(typing_status)
        db.commit()

    return {"message": "Typing status stopped."}


@router.get(
    "/chat/{user_id}/typing",
    status_code=status.HTTP_200_OK,
)
def get_typing_status(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    verify_typing_access(db, current_user.id, user_id)

    expiry_time = datetime.now(UTC) - timedelta(seconds=TYPING_TIMEOUT_SECONDS)

    typing_status = (
        db.query(TypingStatus)
        .filter(
            TypingStatus.sender_id == user_id,
            TypingStatus.recipient_id == current_user.id,
            TypingStatus.updated_at >= expiry_time,
        )
        .first()
    )

    return {
        "is_typing": typing_status is not None,
    }
