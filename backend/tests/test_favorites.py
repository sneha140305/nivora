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

    return (
        {"Authorization": f"Bearer {login.json()['access_token']}"},
        registration.json()["id"],
    )


def test_add_favorite(client):
    headers, _ = create_user(client, "favorite1@example.com")
    _, target_id = create_user(
        client, "favorite2@example.com", "Roommate"
    )

    response = client.post(
        f"/api/favorites/{target_id}",
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["favorite_user_id"] == target_id
    assert response.json()["full_name"] == "Roommate"


def test_get_favorites(client):
    headers, _ = create_user(client, "favorite3@example.com")
    _, target_id = create_user(client, "favorite4@example.com")

    client.post(f"/api/favorites/{target_id}", headers=headers)

    response = client.get("/api/favorites", headers=headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["favorite_user_id"] == target_id


def test_remove_favorite(client):
    headers, _ = create_user(client, "favorite5@example.com")
    _, target_id = create_user(client, "favorite6@example.com")

    client.post(f"/api/favorites/{target_id}", headers=headers)

    response = client.delete(
        f"/api/favorites/{target_id}",
        headers=headers,
    )

    assert response.status_code == 200
    assert client.get("/api/favorites", headers=headers).json() == []


def test_cannot_favorite_self(client):
    headers, user_id = create_user(client, "favorite7@example.com")

    response = client.post(
        f"/api/favorites/{user_id}",
        headers=headers,
    )

    assert response.status_code == 400


def test_cannot_favorite_twice(client):
    headers, _ = create_user(client, "favorite8@example.com")
    _, target_id = create_user(client, "favorite9@example.com")

    client.post(f"/api/favorites/{target_id}", headers=headers)

    response = client.post(
        f"/api/favorites/{target_id}",
        headers=headers,
    )

    assert response.status_code == 400


def test_cannot_favorite_blocked_user(client):
    headers, _ = create_user(client, "favorite10@example.com")
    _, target_id = create_user(client, "favorite11@example.com")

    client.post(f"/api/safety/block/{target_id}", headers=headers)

    response = client.post(
        f"/api/favorites/{target_id}",
        headers=headers,
    )

    assert response.status_code == 400


def test_blocking_removes_existing_favorite(client):
    headers, _ = create_user(client, "favorite12@example.com")
    _, target_id = create_user(client, "favorite13@example.com")

    client.post(f"/api/favorites/{target_id}", headers=headers)
    client.post(f"/api/safety/block/{target_id}", headers=headers)

    response = client.get("/api/favorites", headers=headers)

    assert response.status_code == 200
    assert response.json() == []


def test_favorites_require_authentication(client):
    response = client.get("/api/favorites")
    assert response.status_code == 401