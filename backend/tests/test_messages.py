from contextlib import contextmanager

from conftest import TestingSessionLocal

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

    return headers, registration.json()["id"]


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


@contextmanager
def connect_authenticated_websocket(client, headers):
    token = headers["Authorization"].split(" ", 1)[1]

    with client.websocket_connect("/api/ws") as websocket:
        websocket.send_json({
            "type": "authenticate",
            "token": token,
        })

        authenticated = websocket.receive_json()

        assert authenticated["type"] == "authenticated"

        yield websocket


def test_messages_require_authentication(client):
    response = client.get("/api/messages/conversations")
    assert response.status_code == 401


def test_cannot_message_without_accepted_connection(client):
    sender_headers, _ = create_user(
        client, "message_sender@example.com"
    )
    _, receiver_id = create_user(
        client, "message_receiver@example.com"
    )

    response = client.post(
        f"/api/messages/chat/{receiver_id}",
        headers=sender_headers,
        json={"content": "Hello!"},
    )

    assert response.status_code == 403


def test_send_and_fetch_messages(client):
    sender_headers, sender_id = create_user(
        client, "chat_sender@example.com", "Sender"
    )
    receiver_headers, receiver_id = create_user(
        client, "chat_receiver@example.com", "Receiver"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    sent = client.post(
        f"/api/messages/chat/{receiver_id}",
        headers=sender_headers,
        json={"content": "Hello!"},
    )

    assert sent.status_code == 201
    assert sent.json()["sender_id"] == sender_id
    assert sent.json()["recipient_id"] == receiver_id
    assert sent.json()["content"] == "Hello!"
    assert sent.json()["read_at"] is None

    history = client.get(
        f"/api/messages/chat/{sender_id}",
        headers=receiver_headers,
    )

    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["content"] == "Hello!"


def test_conversations_show_unread_messages(client):
    sender_headers, _ = create_user(
        client, "unread_sender@example.com", "Sender"
    )
    receiver_headers, receiver_id = create_user(
        client, "unread_receiver@example.com", "Receiver"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    client.post(
        f"/api/messages/chat/{receiver_id}",
        headers=sender_headers,
        json={"content": "First message"},
    )

    conversations = client.get(
        "/api/messages/conversations",
        headers=receiver_headers,
    )

    assert conversations.status_code == 200
    assert len(conversations.json()) == 1
    assert conversations.json()[0]["full_name"] == "Sender"
    assert conversations.json()[0]["profile_photo_url"] is None
    assert conversations.json()[0]["last_message"] == "First message"
    assert conversations.json()[0]["unread_count"] == 1


def test_mark_messages_as_read(client):
    sender_headers, sender_id = create_user(
        client, "read_sender@example.com", "Sender"
    )
    receiver_headers, receiver_id = create_user(
        client, "read_receiver@example.com", "Receiver"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    client.post(
        f"/api/messages/chat/{receiver_id}",
        headers=sender_headers,
        json={"content": "Please read this"},
    )

    marked = client.patch(
        f"/api/messages/chat/{sender_id}/read",
        headers=receiver_headers,
    )

    assert marked.status_code == 200
    assert marked.json()["updated_count"] == 1

    conversations = client.get(
        "/api/messages/conversations",
        headers=receiver_headers,
    )

    assert conversations.json()[0]["unread_count"] == 0


def test_cannot_message_yourself(client):
    headers, user_id = create_user(
        client, "self_message@example.com"
    )

    response = client.post(
        f"/api/messages/chat/{user_id}",
        headers=headers,
        json={"content": "Hello myself"},
    )

    assert response.status_code == 400


def test_accepted_connection_without_messages_appears_in_conversations(
    client,
):
    sender_headers, _ = create_user(
        client, "empty_chat_sender@example.com", "Sender"
    )
    receiver_headers, receiver_id = create_user(
        client, "empty_chat_receiver@example.com", "Receiver"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    conversations = client.get(
        "/api/messages/conversations",
        headers=sender_headers,
    )

    assert conversations.status_code == 200
    assert len(conversations.json()) == 1

    conversation = conversations.json()[0]

    assert conversation["user_id"] == receiver_id
    assert conversation["full_name"] == "Receiver"
    assert conversation["last_message"] is None
    assert conversation["last_message_at"] is None
    assert conversation["unread_count"] == 0


def test_conversations_include_online_presence(client):
    viewer_headers, _ = create_user(
        client, "conversation_presence_viewer@example.com"
    )
    user_headers, user_id = create_user(
        client, "conversation_presence_user@example.com"
    )

    create_accepted_connection(
        client,
        viewer_headers,
        user_headers,
        user_id,
    )

    heartbeat = client.post(
        "/api/presence/heartbeat",
        headers=user_headers,
    )
    assert heartbeat.status_code == 200

    response = client.get(
        "/api/messages/conversations",
        headers=viewer_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1

    conversation = response.json()[0]

    assert conversation["user_id"] == user_id
    assert conversation["is_online"] is True
    assert conversation["last_seen_at"] is not None


def test_blocked_users_are_excluded_from_conversations(client):
    viewer_headers, viewer_id = create_user(
        client, "conversation_blocker@example.com"
    )
    blocked_headers, blocked_id = create_user(
        client, "conversation_blocked@example.com"
    )

    create_accepted_connection(
        client,
        viewer_headers,
        blocked_headers,
        blocked_id,
    )

    db = TestingSessionLocal()
    try:
        db.add(
            UserBlock(
                blocker_id=viewer_id,
                blocked_id=blocked_id,
            )
        )
        db.commit()
    finally:
        db.close()

    response = client.get(
        "/api/messages/conversations",
        headers=viewer_headers,
    )

    assert response.status_code == 200
    assert response.json() == []


def test_typing_indicator_lifecycle(client):
    sender_headers, sender_id = create_user(
        client, "typing_sender@example.com", "Sender"
    )
    receiver_headers, receiver_id = create_user(
        client, "typing_receiver@example.com", "Receiver"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    initial = client.get(
        f"/api/messages/chat/{sender_id}/typing",
        headers=receiver_headers,
    )

    assert initial.status_code == 200
    assert initial.json()["is_typing"] is False

    started = client.post(
        f"/api/messages/chat/{receiver_id}/typing",
        headers=sender_headers,
    )

    assert started.status_code == 200

    active = client.get(
        f"/api/messages/chat/{sender_id}/typing",
        headers=receiver_headers,
    )

    assert active.status_code == 200
    assert active.json()["is_typing"] is True

    stopped = client.delete(
        f"/api/messages/chat/{receiver_id}/typing",
        headers=sender_headers,
    )

    assert stopped.status_code == 200

    inactive = client.get(
        f"/api/messages/chat/{sender_id}/typing",
        headers=receiver_headers,
    )

    assert inactive.status_code == 200
    assert inactive.json()["is_typing"] is False


def test_typing_indicator_requires_accepted_connection(client):
    sender_headers, _ = create_user(
        client, "typing_unconnected_sender@example.com"
    )
    _, receiver_id = create_user(
        client, "typing_unconnected_receiver@example.com"
    )

    response = client.post(
        f"/api/messages/chat/{receiver_id}/typing",
        headers=sender_headers,
    )

    assert response.status_code == 403


def test_typing_indicator_rejects_blocked_users(client):
    sender_headers, sender_id = create_user(
        client, "typing_blocked_sender@example.com"
    )
    receiver_headers, receiver_id = create_user(
        client, "typing_blocked_receiver@example.com"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    db = TestingSessionLocal()
    try:
        db.add(
            UserBlock(
                blocker_id=receiver_id,
                blocked_id=sender_id,
            )
        )
        db.commit()
    finally:
        db.close()

    response = client.get(
        f"/api/messages/chat/{sender_id}/typing",
        headers=receiver_headers,
    )

    assert response.status_code == 403


def test_typing_indicator_requires_authentication(client):
    response = client.get("/api/messages/chat/1/typing")
    assert response.status_code == 401


def test_send_image_message(client, monkeypatch):
    sender_headers, sender_id = create_user(
        client, "image_sender@example.com", "Sender"
    )
    receiver_headers, receiver_id = create_user(
        client, "image_receiver@example.com", "Receiver"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    async def mock_upload_chat_image(file):
        return "https://res.cloudinary.com/demo/image/upload/test.jpg"

    monkeypatch.setattr(
        "app.api.messages.upload_chat_image",
        mock_upload_chat_image,
    )

    response = client.post(
        f"/api/messages/chat/{receiver_id}/image",
        headers=sender_headers,
        files={
            "file": (
                "test.jpg",
                b"fake-image-content",
                "image/jpeg",
            )
        },
        data={"caption": "Check out this picture!"},
    )

    assert response.status_code == 201
    assert response.json()["sender_id"] == sender_id
    assert response.json()["recipient_id"] == receiver_id
    assert response.json()["content"] == "Check out this picture!"
    assert response.json()["image_url"] == (
        "https://res.cloudinary.com/demo/image/upload/test.jpg"
    )

    history = client.get(
        f"/api/messages/chat/{sender_id}",
        headers=receiver_headers,
    )

    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["image_url"] is not None


def test_send_image_without_caption(client, monkeypatch):
    sender_headers, _ = create_user(
        client, "image_only_sender@example.com"
    )
    receiver_headers, receiver_id = create_user(
        client, "image_only_receiver@example.com"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    async def mock_upload_chat_image(file):
        return "https://res.cloudinary.com/demo/image/upload/photo.jpg"

    monkeypatch.setattr(
        "app.api.messages.upload_chat_image",
        mock_upload_chat_image,
    )

    response = client.post(
        f"/api/messages/chat/{receiver_id}/image",
        headers=sender_headers,
        files={
            "file": (
                "photo.jpg",
                b"fake-image-content",
                "image/jpeg",
            )
        },
    )

    assert response.status_code == 201
    assert response.json()["content"] == "Image"
    assert response.json()["image_url"].endswith("photo.jpg")


def test_text_message_is_delivered_in_real_time(client):
    sender_headers, sender_id = create_user(
        client, "realtime_sender@example.com", "Sender"
    )
    receiver_headers, receiver_id = create_user(
        client, "realtime_receiver@example.com", "Receiver"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    with connect_authenticated_websocket(
        client, receiver_headers
    ) as websocket:
        response = client.post(
            f"/api/messages/chat/{receiver_id}",
            headers=sender_headers,
            json={"content": "Hello in real time!"},
        )

        assert response.status_code == 201

        event = websocket.receive_json()

        assert event["type"] == "new_message"
        assert event["message"]["sender_id"] == sender_id
        assert event["message"]["recipient_id"] == receiver_id
        assert event["message"]["content"] == "Hello in real time!"


def test_image_message_is_delivered_in_real_time(
    client, monkeypatch
):
    sender_headers, sender_id = create_user(
        client, "realtime_image_sender@example.com", "Sender"
    )
    receiver_headers, receiver_id = create_user(
        client, "realtime_image_receiver@example.com", "Receiver"
    )

    create_accepted_connection(
        client,
        sender_headers,
        receiver_headers,
        receiver_id,
    )

    async def mock_upload_chat_image(file):
        return (
            "https://res.cloudinary.com/demo/image/upload/realtime.jpg"
        )

    monkeypatch.setattr(
        "app.api.messages.upload_chat_image",
        mock_upload_chat_image,
    )

    with connect_authenticated_websocket(
        client, receiver_headers
    ) as websocket:
        response = client.post(
            f"/api/messages/chat/{receiver_id}/image",
            headers=sender_headers,
            files={
                "file": (
                    "realtime.jpg",
                    b"fake-image-content",
                    "image/jpeg",
                )
            },
            data={"caption": "Live image"},
        )

        assert response.status_code == 201

        event = websocket.receive_json()

        assert event["type"] == "new_message"
        assert event["message"]["sender_id"] == sender_id
        assert event["message"]["recipient_id"] == receiver_id
        assert event["message"]["content"] == "Live image"
        assert event["message"]["image_url"].endswith("realtime.jpg")