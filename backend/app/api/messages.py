from datetime import UTC, datetime

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy import and_, desc, func, or_
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.api.presence import calculate_presence
from app.database.session import get_db
from app.models import ConnectionRequest, Message, User
from app.schemas.message import (
    ConversationResponse,
    MessageCreate,
    MessageResponse,
)
from app.services.chat_image import upload_chat_image
from app.services.notification import create_notification
from app.services.safety import is_blocked
from app.services.websocket_manager import manager

router = APIRouter(prefix="/api/messages", tags=["Messages"])


def verify_accepted_connection(
    db: Session,
    current_user_id: int,
    other_user_id: int,
):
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
            detail="Messaging is allowed only between accepted connections.",
        )
    
async def broadcast_message(message: Message):
    await manager.send_to_user(
        message.recipient_id,
        {
            "type": "new_message",
            "message": MessageResponse.model_validate(message).model_dump(
                mode="json"
            ),
        },
    )

@router.post(
    "/chat/{user_id}/image",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_image_message(
    user_id: int,
    file: UploadFile = File(...),
    caption: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot message yourself.",
        )

    if is_blocked(db, current_user.id, user_id):
        raise HTTPException(
            status_code=403,
            detail="Messaging is unavailable with this user.",
        )

    recipient = db.query(User).filter(
        User.id == user_id
    ).first()

    if not recipient or not recipient.is_active:
        raise HTTPException(
            status_code=404,
            detail="User not found.",
        )

    verify_accepted_connection(
        db,
        current_user.id,
        user_id,
    )

    if len(caption) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Caption cannot exceed 2000 characters.",
        )

    image_url = await upload_chat_image(file)

    message = Message(
        sender_id=current_user.id,
        recipient_id=user_id,
        content=caption.strip() or "Image",
        image_url=image_url,
    )

    db.add(message)

    create_notification(
        db=db,
        user_id=user_id,
        actor_id=current_user.id,
        notification_type="new_message",
        title="New Image",
        message=f"{current_user.full_name} shared an image with you.",
        link=f"/messages/{current_user.id}",
    )

    db.commit()
    db.refresh(message)
    await broadcast_message(message)

    return message

@router.post(
    "/chat/{user_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    user_id: int,
    message_data: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot message yourself.",
        )

    if is_blocked(db, current_user.id, user_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Messaging is unavailable with this user.",
        )

    recipient = db.query(User).filter(User.id == user_id).first()

    if not recipient or not recipient.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    verify_accepted_connection(db, current_user.id, user_id)

    message = Message(
        sender_id=current_user.id,
        recipient_id=user_id,
        content=message_data.content.strip(),
    )

    if not message.content:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message cannot be empty.",
        )
    
    db.add(message)

    create_notification(
        db=db,
        user_id=user_id,
        actor_id=current_user.id,
        notification_type="new_message",
        title="New Message",
        message=f"{current_user.full_name} sent you a message.",
        link=f"/messages/{current_user.id}",
    )

    db.commit()
    db.refresh(message)
    await broadcast_message(message)
    return message


@router.get(
    "/conversations",
    response_model=list[ConversationResponse],
)
def get_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    accepted_connections = (
        db.query(ConnectionRequest)
        .filter(
            ConnectionRequest.status == "accepted",
            or_(
                ConnectionRequest.sender_id == current_user.id,
                ConnectionRequest.receiver_id == current_user.id,
            ),
        )
        .all()
    )

    connected_user_ids = {
        connection.receiver_id
        if connection.sender_id == current_user.id
        else connection.sender_id
        for connection in accepted_connections
    }

    conversations = []

    for user_id in connected_user_ids:
        other_user = db.query(User).filter(User.id == user_id).first()

        if not other_user or not other_user.is_active:
            continue
        if is_blocked(db, current_user.id, user_id):
            continue

        last_message = (
            db.query(Message)
            .filter(
                or_(
                    and_(
                        Message.sender_id == current_user.id,
                        Message.recipient_id == user_id,
                    ),
                    and_(
                        Message.sender_id == user_id,
                        Message.recipient_id == current_user.id,
                    ),
                )
            )
            .order_by(desc(Message.created_at), desc(Message.id))
            .first()
        )

        unread_count = (
            db.query(func.count(Message.id))
            .filter(
                Message.sender_id == user_id,
                Message.recipient_id == current_user.id,
                Message.read_at.is_(None),
            )
            .scalar()
        )

        conversations.append(
            ConversationResponse(
                user_id=user_id,
                full_name=other_user.full_name,
                profile_photo_url=other_user.profile_photo_url,
                last_message=(
                    "📷 Image"
                    if last_message and last_message.image_url
                    and last_message.content == "Image"
                    else last_message.content if last_message else None
                ),
                last_message_at=last_message.created_at if last_message else None,
                unread_count=unread_count or 0,
                is_online=calculate_presence(other_user.last_seen_at),
                last_seen_at=other_user.last_seen_at,
            )
        )

    conversations.sort(
        key=lambda conversation: (
            conversation.last_message_at.timestamp()
            if conversation.last_message_at
            else 0
        ),
        reverse=True,
    )

    return conversations


@router.get(
    "/chat/{user_id}",
    response_model=list[MessageResponse],
)
def get_messages(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid conversation.",
        )

    verify_accepted_connection(db, current_user.id, user_id)

    messages = (
        db.query(Message)
        .filter(
            or_(
                and_(
                    Message.sender_id == current_user.id,
                    Message.recipient_id == user_id,
                ),
                and_(
                    Message.sender_id == user_id,
                    Message.recipient_id == current_user.id,
                ),
            )
        )
        .order_by(Message.created_at.asc(), Message.id.asc())
        .all()
    )

    return messages


@router.patch(
    "/chat/{user_id}/read",
    status_code=status.HTTP_200_OK,
)
def mark_messages_as_read(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid conversation.",
        )

    verify_accepted_connection(db, current_user.id, user_id)

    unread_messages = (
        db.query(Message)
        .filter(
            Message.sender_id == user_id,
            Message.recipient_id == current_user.id,
            Message.read_at.is_(None),
        )
        .all()
    )

    read_time = datetime.now(UTC)

    for message in unread_messages:
        message.read_at = read_time

    db.commit()

    return {
        "message": "Messages marked as read.",
        "updated_count": len(unread_messages),
    }
