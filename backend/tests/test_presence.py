from datetime import UTC, datetime, timedelta

from conftest import TestingSessionLocal
from app.models import User
from app.models.user_block import UserBlock


def create_user(client, email, full_name="Test User"):
    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "NivoraTest@123",
        },
    )
    assert registration.status_code == 201

    user_id = registration.json()["id"]

    login = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "NivoraTest@123",
        },
    )

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    profile = client.post(
        "/api/profile/",
        headers=headers,
        json={"city": "Indore"},
    )
    assert profile.status_code == 201

    return headers, user_id


def create_accepted_connection(
    client,
    sender_headers,
    receiver_headers,
    receiver_id,
):
    request = client.post(
        "/api/connections/",
        headers=sender_headers,
        json={"receiver_id": receiver_id},
    )
    assert request.status_code == 201

    response = client.patch(
        f"/api/connections/{request.json()['id']}",
        headers=receiver_headers,
        json={"status": "accepted"},
    )
    assert response.status_code == 200


def test_heartbeat_requires_authentication(client):
    response = client.post("/api/presence/heartbeat")

    assert response.status_code == 401


def test_heartbeat_updates_last_seen(client):
    headers, user_id = create_user(
        client, "presence_heartbeat@example.com"
    )

    response = client.post(
        "/api/presence/heartbeat",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Presence updated."
    assert response.json()["last_seen_at"] is not None

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        assert user.last_seen_at is not None
    finally:
        db.close()


def test_presence_shows_online_for_recent_heartbeat(client):
    user_headers, user_id = create_user(
        client, "presence_online_user@example.com"
    )
    viewer_headers, _ = create_user(
        client, "presence_online_viewer@example.com"
    )

    create_accepted_connection(
        client,
        viewer_headers,
        user_headers,
        user_id,
    )

    client.post(
        "/api/presence/heartbeat",
        headers=user_headers,
    )

    response = client.get(
        f"/api/presence/{user_id}",
        headers=viewer_headers,
    )

    assert response.status_code == 200
    assert response.json()["is_online"] is True
    assert response.json()["last_seen_at"] is not None


def test_presence_shows_offline_after_two_minutes(client):
    user_headers, user_id = create_user(
        client, "presence_offline_user@example.com"
    )
    viewer_headers, _ = create_user(
        client, "presence_offline_viewer@example.com"
    )

    create_accepted_connection(
        client,
        viewer_headers,
        user_headers,
        user_id,
    )

    db = TestingSessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        user.last_seen_at = datetime.now(UTC) - timedelta(minutes=3)
        db.commit()
    finally:
        db.close()

    response = client.get(
        f"/api/presence/{user_id}",
        headers=viewer_headers,
    )

    assert response.status_code == 200
    assert response.json()["is_online"] is False


def test_presence_requires_accepted_connection(client):
    viewer_headers, _ = create_user(
        client, "presence_unconnected_viewer@example.com"
    )
    _, other_user_id = create_user(
        client, "presence_unconnected_user@example.com"
    )

    response = client.get(
        f"/api/presence/{other_user_id}",
        headers=viewer_headers,
    )

    assert response.status_code == 403


def test_blocked_users_cannot_view_presence(client):
    blocker_headers, blocker_id = create_user(
        client, "presence_blocker@example.com"
    )
    blocked_headers, blocked_id = create_user(
        client, "presence_blocked@example.com"
    )

    create_accepted_connection(
        client,
        blocker_headers,
        blocked_headers,
        blocked_id,
    )

    db = TestingSessionLocal()
    try:
        db.add(
            UserBlock(
                blocker_id=blocker_id,
                blocked_id=blocked_id,
            )
        )
        db.commit()
    finally:
        db.close()

    response = client.get(
        f"/api/presence/{blocked_id}",
        headers=blocker_headers,
    )

    assert response.status_code == 403