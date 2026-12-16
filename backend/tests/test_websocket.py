from datetime import UTC, datetime, timedelta

import jwt
import pytest
from starlette.websockets import WebSocketDisconnect

from app.core.config import ALGORITHM, SECRET_KEY
from app.models.user import User


def create_verified_user(client, verification_emails, email):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "WebSocket Test User",
            "email": email,
            "password": "NivoraTest@123",
        },
    )
    assert response.status_code == 201

    verification_response = client.post(
        "/api/auth/verify-email",
        json={"token": verification_emails[-1]["token"]},
    )
    assert verification_response.status_code == 200

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "NivoraTest@123",
        },
    )
    assert login_response.status_code == 200

    return login_response.json()["access_token"]


def test_websocket_authentication_success(client, verification_emails):
    token = create_verified_user(
        client,
        verification_emails,
        "wsvalid@example.com",
    )

    with client.websocket_connect("/api/ws") as websocket:
        websocket.send_json({
            "type": "authenticate",
            "token": token,
        })

        response = websocket.receive_json()

        assert response["type"] == "authenticated"
        assert response["message"] == "WebSocket connection established."


def test_websocket_rejects_invalid_token(client):
    with client.websocket_connect("/api/ws") as websocket:
        websocket.send_json({
            "type": "authenticate",
            "token": "invalid-token",
        })

        with pytest.raises(WebSocketDisconnect) as exc:
            websocket.receive_json()

        assert exc.value.code == 1008


def test_websocket_rejects_expired_token(
    client,
    verification_emails,
):
    token = create_verified_user(
        client,
        verification_emails,
        "wsexpired@example.com",
    )

    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=[ALGORITHM],
        options={"verify_exp": False},
    )

    payload["exp"] = datetime.now(UTC) - timedelta(minutes=5)

    expired_token = jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    with client.websocket_connect("/api/ws") as websocket:
        websocket.send_json({
            "type": "authenticate",
            "token": expired_token,
        })

        with pytest.raises(WebSocketDisconnect) as exc:
            websocket.receive_json()

        assert exc.value.code == 1008


def test_websocket_rejects_inactive_user(
    client,
    db_session,
    verification_emails,
):
    token = create_verified_user(
        client,
        verification_emails,
        "wsinactive@example.com",
    )

    user = (
        db_session.query(User)
        .filter(User.email == "wsinactive@example.com")
        .first()
    )

    assert user is not None

    user.is_active = False
    db_session.commit()

    with client.websocket_connect("/api/ws") as websocket:
        websocket.send_json({
            "type": "authenticate",
            "token": token,
        })

        with pytest.raises(WebSocketDisconnect) as exc:
            websocket.receive_json()

        assert exc.value.code == 1008


def test_websocket_rejects_outdated_token_version(
    client,
    db_session,
    verification_emails,
):
    token = create_verified_user(
        client,
        verification_emails,
        "wsversion@example.com",
    )

    user = (
        db_session.query(User)
        .filter(User.email == "wsversion@example.com")
        .first()
    )

    assert user is not None

    user.token_version += 1
    db_session.commit()

    with client.websocket_connect("/api/ws") as websocket:
        websocket.send_json({
            "type": "authenticate",
            "token": token,
        })

        with pytest.raises(WebSocketDisconnect) as exc:
            websocket.receive_json()

        assert exc.value.code == 1008


@pytest.mark.parametrize(
    "auth_data",
    [
        {},
        {"type": "wrong", "token": "some-token"},
        {"type": "authenticate"},
        {"type": "authenticate", "token": 123},
    ],
)
def test_websocket_rejects_malformed_authentication(
    client,
    auth_data,
):
    with client.websocket_connect("/api/ws") as websocket:
        websocket.send_json(auth_data)

        with pytest.raises(WebSocketDisconnect) as exc:
            websocket.receive_json()

        assert exc.value.code == 1008