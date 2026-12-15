from datetime import UTC, datetime, timedelta

from app.models.user import User

def test_register_user(client, verification_emails):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "testuser@example.com",
            "password": "NivoraTest@123",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "testuser@example.com"
    assert "hashed_password" not in response.json()
    assert len(verification_emails) == 1
    assert verification_emails[0]["email"] == "testuser@example.com"


def test_duplicate_registration(client, verification_emails):
    user_data = {
        "full_name": "Test User",
        "email": "duplicate@example.com",
        "password": "NivoraTest@123",
    }

    first_response = client.post("/api/auth/register", json=user_data)
    second_response = client.post("/api/auth/register", json=user_data)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_login_user(client, verification_emails):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "login@example.com",
            "password": "NivoraTest@123",
        },
    )

    token = verification_emails[-1]["token"]

    verification_response = client.post(
        "/api/auth/verify-email",
        json={"token": token},
    )

    assert verification_response.status_code == 200

    response = client.post(
        "/api/auth/login",
        json={
            "email": "login@example.com",
            "password": "NivoraTest@123",
        },
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_unverified_user(client, verification_emails):
    client.post(
        "/api/auth/register",
        json={
            "full_name": "Unverified User",
            "email": "unverified@example.com",
            "password": "NivoraTest@123",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "unverified@example.com",
            "password": "NivoraTest@123",
        },
    )

    assert response.status_code == 401


def test_verify_email_invalid_token(client):
    response = client.post(
        "/api/auth/verify-email",
        json={"token": "invalid-verification-token-123456"},
    )

    assert response.status_code == 400


def test_get_current_user(client, verification_emails):
    token = create_authenticated_user(
        client,
        "Test User",
        "profile@example.com",
        verification_emails,
    )

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "profile@example.com"


def test_get_current_user_without_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401


def create_authenticated_user(client, full_name, email, verification_emails):
    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "NivoraTest@123",
        },
    )

    assert register_response.status_code == 201

    verification_token = verification_emails[-1]["token"]

    verify_response = client.post(
        "/api/auth/verify-email",
        json={"token": verification_token},
    )

    assert verify_response.status_code == 200

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "NivoraTest@123",
        },
    )

    assert login_response.status_code == 200

    return login_response.json()["access_token"]


def test_update_account_details(client, verification_emails):
    token = create_authenticated_user(
        client,
        "Original User",
        "original@example.com",
        verification_emails,
    )

    response = client.put(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "Updated User",
            "email": "updated@example.com",
        },
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated User"
    assert response.json()["email"] == "updated@example.com"
    assert "hashed_password" not in response.json()

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": "updated@example.com",
            "password": "NivoraTest@123",
        },
    )

    assert login_response.status_code == 200


def test_update_account_duplicate_email(client, verification_emails):
    token = create_authenticated_user(
        client,
        "First User",
        "first@example.com",
        verification_emails,
    )

    create_authenticated_user(
        client,
        "Second User",
        "second@example.com",
        verification_emails,
    )

    response = client.put(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": "First User Updated",
            "email": "second@example.com",
        },
    )

    assert response.status_code == 409


def test_update_account_requires_authentication(client):
    response = client.put(
        "/api/auth/me",
        json={
            "full_name": "Updated User",
            "email": "updated@example.com",
        },
    )

    assert response.status_code == 401


def test_update_account_rejects_invalid_data(client, verification_emails):
    token = create_authenticated_user(
        client,
        "Test User",
        "testupdate@example.com",
        verification_emails,
    )

    response = client.put(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "full_name": " ",
            "email": "invalid-email",
        },
    )

    assert response.status_code == 422


def test_change_password_successfully(client, verification_emails):
    token = create_authenticated_user(
        client,
        "Password User",
        "passwordchange@example.com",
        verification_emails,
    )

    old_headers = {"Authorization": f"Bearer {token}"}

    before_change = client.get(
        "/api/auth/me",
        headers=old_headers,
    )
    assert before_change.status_code == 200

    response = client.put(
        "/api/auth/change-password",
        headers=old_headers,
        json={
            "current_password": "NivoraTest@123",
            "new_password": "NewNivora@456",
        },
    )

    assert response.status_code == 200

    old_login = client.post(
        "/api/auth/login",
        json={
            "email": "passwordchange@example.com",
            "password": "NivoraTest@123",
        },
    )
    assert old_login.status_code == 401

    invalidated_session = client.get(
        "/api/auth/me",
        headers=old_headers,
    )
    assert invalidated_session.status_code == 401

    new_login = client.post(
        "/api/auth/login",
        json={
            "email": "passwordchange@example.com",
            "password": "NewNivora@456",
        },
    )
    assert new_login.status_code == 200

    new_token = new_login.json()["access_token"]

    after_change = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {new_token}"},
    )
    assert after_change.status_code == 200


def test_change_password_incorrect_current_password(
    client, verification_emails
):
    token = create_authenticated_user(
        client,
        "Password User",
        "incorrectcurrent@example.com",
        verification_emails,
    )

    response = client.put(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "WrongPassword@123",
            "new_password": "NewNivora@456",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Current password is incorrect"


def test_change_password_requires_authentication(client):
    response = client.put(
        "/api/auth/change-password",
        json={
            "current_password": "NivoraTest@123",
            "new_password": "NewNivora@456",
        },
    )

    assert response.status_code == 401


def test_change_password_rejects_short_password(
    client, verification_emails
):
    token = create_authenticated_user(
        client,
        "Password User",
        "shortpassword@example.com",
        verification_emails,
    )

    response = client.put(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "NivoraTest@123",
            "new_password": "short",
        },
    )

    assert response.status_code == 422


def test_change_password_rejects_same_password(
    client, verification_emails
):
    token = create_authenticated_user(
        client,
        "Password User",
        "samepassword@example.com",
        verification_emails,
    )

    response = client.put(
        "/api/auth/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": "NivoraTest@123",
            "new_password": "NivoraTest@123",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "New password must be different from current password"
    )


def test_login_wrong_password(client, verification_emails):
    create_authenticated_user(
        client,
        "Test User",
        "wrongpass@example.com",
        verification_emails,
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "wrongpass@example.com",
            "password": "WrongPassword@123",
        },
    )

    assert response.status_code == 401

def test_password_reset_successfully(
    client, verification_emails, password_reset_emails
):
    old_token = create_authenticated_user(
        client,
        "Reset User",
        "reset@example.com",
        verification_emails,
    )

    request_response = client.post(
        "/api/auth/forgot-password",
        json={"email": "reset@example.com"},
    )

    assert request_response.status_code == 200
    assert len(password_reset_emails) == 1

    reset_token = password_reset_emails[0]["token"]

    reset_response = client.post(
        "/api/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "NewNivora@456",
        },
    )

    assert reset_response.status_code == 200

    # Old password must fail.
    old_login = client.post(
        "/api/auth/login",
        json={
            "email": "reset@example.com",
            "password": "NivoraTest@123",
        },
    )
    assert old_login.status_code == 401

    # New password must work.
    new_login = client.post(
        "/api/auth/login",
        json={
            "email": "reset@example.com",
            "password": "NewNivora@456",
        },
    )
    assert new_login.status_code == 200

    # Previously issued session must be invalidated.
    old_session = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {old_token}"},
    )
    assert old_session.status_code == 401

    # Reset token must not be reusable.
    reused_token = client.post(
        "/api/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "AnotherNivora@789",
        },
    )
    assert reused_token.status_code == 400

def test_password_reset_invalid_token(client):
    response = client.post(
        "/api/auth/reset-password",
        json={
            "token": "invalid-password-reset-token-123456",
            "new_password": "NewNivora@456",
        },
    )

    assert response.status_code == 400

def test_password_reset_expired_token(
    client, db_session, verification_emails, password_reset_emails
):
    create_authenticated_user(
        client,
        "Expired User",
        "expired@example.com",
        verification_emails,
    )

    client.post(
        "/api/auth/forgot-password",
        json={"email": "expired@example.com"},
    )

    reset_token = password_reset_emails[0]["token"]

    user = db_session.query(User).filter(
        User.email == "expired@example.com"
    ).first()

    user.password_reset_token_expires_at = (
        datetime.now(UTC) - timedelta(minutes=5)
    )
    db_session.commit()

    response = client.post(
        "/api/auth/reset-password",
        json={
            "token": reset_token,
            "new_password": "NewNivora@456",
        },
    )

    assert response.status_code == 400

def test_forgot_password_unknown_email(
    client, password_reset_emails
):
    response = client.post(
        "/api/auth/forgot-password",
        json={"email": "unknown@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "If an eligible account exists, a password reset link has been sent."
    )
    assert len(password_reset_emails) == 0

def test_forgot_password_known_email(
    client, verification_emails, password_reset_emails
):
    create_authenticated_user(
        client,
        "Known User",
        "known@example.com",
        verification_emails,
    )

    response = client.post(
        "/api/auth/forgot-password",
        json={"email": "known@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == (
        "If an eligible account exists, a password reset link has been sent."
    )
    assert len(password_reset_emails) == 1