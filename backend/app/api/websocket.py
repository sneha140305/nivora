import asyncio
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import User
from app.services.websocket_manager import manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/api/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    db: Annotated[Session, Depends(get_db)],
):
    await websocket.accept()

    user_id = None

    try:
        # Wait for the client to send authentication details.
        try:
            auth_data = await asyncio.wait_for(
                websocket.receive_json(),
                timeout=5,
            )
        except TimeoutError:
            await websocket.close(code=1008)
            return

        # Validate the authentication message.
        if (
            not isinstance(auth_data, dict)
            or auth_data.get("type") != "authenticate"
            or not isinstance(auth_data.get("token"), str)
        ):
            await websocket.close(code=1008)
            return

        # Decode and validate the JWT.
        try:
            payload = decode_access_token(auth_data["token"])
            user_id = int(payload.get("sub"))
        except (jwt.InvalidTokenError, TypeError, ValueError):
            await websocket.close(code=1008)
            return

        # Verify that the user exists and is still authorized.
        user = db.query(User).filter(User.id == user_id).first()

        if (
            not user
            or not user.is_active
            or payload.get("token_version") != user.token_version
        ):
            await websocket.close(code=1008)
            return

        # Register the authenticated WebSocket connection.
        await manager.connect(user_id, websocket)

        await websocket.send_json(
            {
                "type": "authenticated",
                "message": "WebSocket connection established.",
            }
        )

        # Keep the connection alive.
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        pass

    finally:
        if user_id is not None:
            await manager.disconnect(user_id, websocket)