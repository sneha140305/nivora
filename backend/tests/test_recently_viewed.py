from datetime import UTC, datetime, timedelta

from app.models.recently_viewed import RecentlyViewed
from app.models.user import User
from app.models.user_block import UserBlock
from app.services.recently_viewed import (
    get_recently_viewed,
    record_profile_view,
)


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
        json={
            "city": "Indore",
            "sleep_time": "23:00",
            "wake_time": "07:00",
        },
    )
    assert profile.status_code == 201

    return headers, registration.json()["id"]


def test_recently_viewed_requires_authentication(client):
    response = client.get("/api/recently-viewed/")

    assert response.status_code == 401


def test_viewing_profile_records_recently_viewed(client, db_session):
    viewer_headers, viewer_id = create_user(
        client, "viewer@example.com", "Viewer"
    )
    _, viewed_id = create_user(
        client, "viewed@example.com", "Viewed User"
    )

    response = client.get(
        f"/api/matching/{viewed_id}",
        headers=viewer_headers,
    )

    assert response.status_code == 200

    records = (
        db_session.query(RecentlyViewed)
        .filter_by(viewer_id=viewer_id)
        .all()
    )

    assert len(records) == 1
    assert records[0].viewed_user_id == viewed_id


def test_revisiting_profile_updates_existing_record(
    client,
    db_session,
):
    viewer_headers, viewer_id = create_user(
        client, "viewer2@example.com", "Viewer"
    )
    _, viewed_id = create_user(
        client, "viewed2@example.com", "Viewed User"
    )

    old_time = datetime.now(UTC) - timedelta(days=2)

    record_profile_view(db_session, viewer_id, viewed_id)

    record = (
        db_session.query(RecentlyViewed)
        .filter_by(
            viewer_id=viewer_id,
            viewed_user_id=viewed_id,
        )
        .first()
    )
    record.viewed_at = old_time
    db_session.commit()

    response = client.get(
        f"/api/matching/{viewed_id}",
        headers=viewer_headers,
    )

    assert response.status_code == 200

    records = (
        db_session.query(RecentlyViewed)
        .filter_by(
            viewer_id=viewer_id,
            viewed_user_id=viewed_id,
        )
        .all()
    )

    assert len(records) == 1

    updated_time = records[0].viewed_at

    if updated_time.tzinfo is None:
        updated_time = updated_time.replace(tzinfo=UTC)

    assert updated_time > old_time


def test_recently_viewed_are_sorted_by_latest_visit(
    client,
    db_session,
):
    _, viewer_id = create_user(
        client, "viewer3@example.com", "Viewer"
    )
    _, first_id = create_user(
        client, "first@example.com", "First User"
    )
    _, second_id = create_user(
        client, "second@example.com", "Second User"
    )

    record_profile_view(db_session, viewer_id, first_id)
    record_profile_view(db_session, viewer_id, second_id)

    records = (
        db_session.query(RecentlyViewed)
        .filter_by(viewer_id=viewer_id)
        .all()
    )

    for record in records:
        record.viewed_at = (
            datetime.now(UTC) - timedelta(days=2)
            if record.viewed_user_id == first_id
            else datetime.now(UTC) - timedelta(days=1)
        )

    db_session.commit()

    result = get_recently_viewed(db_session, viewer_id)

    assert len(result) == 2
    assert result[0]["user_id"] == second_id
    assert result[1]["user_id"] == first_id


def test_blocked_and_inactive_users_are_excluded(
    client,
    db_session,
):
    _, viewer_id = create_user(
        client, "viewer4@example.com", "Viewer"
    )
    _, blocked_id = create_user(
        client, "blocked@example.com", "Blocked User"
    )
    _, inactive_id = create_user(
        client, "inactive@example.com", "Inactive User"
    )
    _, active_id = create_user(
        client, "active@example.com", "Active User"
    )

    record_profile_view(db_session, viewer_id, blocked_id)
    record_profile_view(db_session, viewer_id, inactive_id)
    record_profile_view(db_session, viewer_id, active_id)

    db_session.add(
        UserBlock(
            blocker_id=viewer_id,
            blocked_id=blocked_id,
        )
    )

    inactive_user = (
        db_session.query(User)
        .filter_by(id=inactive_id)
        .first()
    )
    inactive_user.is_active = False

    db_session.commit()

    result = get_recently_viewed(db_session, viewer_id)

    result_ids = [item["user_id"] for item in result]

    assert active_id in result_ids
    assert blocked_id not in result_ids
    assert inactive_id not in result_ids


def test_clearing_recently_viewed_history(client, db_session):
    _, viewer_id = create_user(
        client, "viewer5@example.com", "Viewer"
    )
    _, viewed_id = create_user(
        client, "viewed5@example.com", "Viewed User"
    )

    record_profile_view(db_session, viewer_id, viewed_id)

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "viewer5@example.com",
            "password": "NivoraTest@123",
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.delete(
        "/api/recently-viewed/",
        headers=headers,
    )

    assert response.status_code == 200

    records = (
        db_session.query(RecentlyViewed)
        .filter_by(viewer_id=viewer_id)
        .all()
    )

    assert len(records) == 0


def test_user_cannot_view_their_own_profile(client, db_session):
    headers, user_id = create_user(
        client, "selfview@example.com", "Self User"
    )

    response = client.get(
        f"/api/matching/{user_id}",
        headers=headers,
    )

    assert response.status_code == 400

    records = (
        db_session.query(RecentlyViewed)
        .filter_by(viewer_id=user_id)
        .all()
    )

    assert len(records) == 0