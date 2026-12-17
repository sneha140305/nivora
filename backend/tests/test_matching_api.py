def create_user(client, email, full_name):
    # Register user
    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "NivoraTest@123",
        },
    )
    assert register_response.status_code == 201

    # Login user
    login_response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "NivoraTest@123",
        },
    )
    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def create_lifestyle_profile(client, headers, **overrides):
    profile_data = {
        "city": "Indore",
        "occupation": "student",
        "bio": "Looking for a compatible roommate.",
        "budget_min": 5000,
        "budget_max": 10000,
        "sleep_time": "23:00",
        "wake_time": "07:00",
        "work_schedule": "day_shift",
        "cleanliness_level": "moderate",
        "noise_tolerance": "medium",
        "food_preference": "vegetarian",
        "social_level": "balanced",
        "guest_frequency": "sometimes",
        "pets_allowed": True,
    }

    profile_data.update(overrides)

    response = client.post(
        "/api/profile/",
        headers=headers,
        json=profile_data,
    )

    assert response.status_code == 201
    return response


def test_matching_requires_authentication(client):
    response = client.get("/api/matching/")

    assert response.status_code == 401


def test_matching_requires_own_lifestyle_profile(client):
    headers = create_user(
        client,
        "matching1@example.com",
        "Matching User",
    )

    response = client.get(
        "/api/matching/",
        headers=headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Please create your lifestyle profile first."
    )


def test_matching_excludes_current_user(client):
    headers = create_user(
        client,
        "matching2@example.com",
        "Current User",
    )

    create_lifestyle_profile(client, headers)

    response = client.get(
        "/api/matching/",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total_matches"] == 0
    assert response.json()["matches"] == []


def test_matching_finds_compatible_roommates(client):
    current_headers = create_user(
        client,
        "matching3@example.com",
        "Current User",
    )

    create_lifestyle_profile(client, current_headers)

    candidate_headers = create_user(
        client,
        "matching4@example.com",
        "Compatible User",
    )

    create_lifestyle_profile(client, candidate_headers)

    response = client.get(
        "/api/matching/",
        headers=current_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_matches"] == 1
    assert data["matches"][0]["full_name"] == "Compatible User"
    assert data["matches"][0]["compatibility_score"] == 100


def test_matching_filters_by_city(client):
    current_headers = create_user(
        client,
        "matching5@example.com",
        "Current User",
    )

    create_lifestyle_profile(client, current_headers)

    candidate_headers = create_user(
        client,
        "matching6@example.com",
        "Bhopal User",
    )

    create_lifestyle_profile(
        client,
        candidate_headers,
        city="Bhopal",
    )

    response = client.get(
        "/api/matching/?city=Bhopal",
        headers=current_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_matches"] == 1
    assert response.json()["matches"][0]["city"] == "Bhopal"


def test_matching_sorts_by_compatibility(client):
    current_headers = create_user(
        client,
        "matching7@example.com",
        "Current User",
    )

    create_lifestyle_profile(client, current_headers)

    # Highly compatible candidate
    best_headers = create_user(
        client,
        "matching8@example.com",
        "Best Match",
    )

    create_lifestyle_profile(client, best_headers)

    # Less compatible candidate
    other_headers = create_user(
        client,
        "matching9@example.com",
        "Other Match",
    )

    create_lifestyle_profile(
        client,
        other_headers,
        sleep_time="03:00",
        wake_time="11:00",
        cleanliness_level="relaxed",
        noise_tolerance="high",
        budget_min=15000,
        budget_max=20000,
        social_level="extrovert",
        guest_frequency="frequently",
        food_preference="non_vegetarian",
        pets_allowed=False,
    )

    response = client.get(
        "/api/matching/",
        headers=current_headers,
    )

    assert response.status_code == 200

    matches = response.json()["matches"]

    assert len(matches) == 2
    assert matches[0]["full_name"] == "Best Match"
    assert matches[0]["compatibility_score"] >= (
        matches[1]["compatibility_score"]
    )

def test_roommate_details_requires_authentication(client):
    response = client.get("/api/matching/2")

    assert response.status_code == 401


def test_get_roommate_details(client):
    current_headers = create_user(
        client,
        "details1@example.com",
        "Current User",
    )
    create_lifestyle_profile(client, current_headers)

    roommate_headers = create_user(
        client,
        "details2@example.com",
        "Roommate User",
    )
    profile_response = create_lifestyle_profile(
        client,
        roommate_headers,
        city="Bhopal",
        occupation="working_professional",
        bio="A quiet and responsible person.",
        budget_min=7000,
        budget_max=12000,
        sleep_time="22:30",
        wake_time="06:30",
        work_schedule="remote",
        cleanliness_level="very_clean",
        noise_tolerance="low",
        food_preference="vegetarian",
        social_level="introvert",
        guest_frequency="rarely",
        pets_allowed=False,
    )

    roommate_id = profile_response.json()["user_id"]

    response = client.get(
        f"/api/matching/{roommate_id}",
        headers=current_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["user_id"] == roommate_id
    assert data["full_name"] == "Roommate User"
    assert data["city"] == "Bhopal"
    assert data["occupation"] == "working_professional"
    assert data["bio"] == "A quiet and responsible person."
    assert data["budget_min"] == 7000
    assert data["budget_max"] == 12000
    assert data["sleep_time"] == "22:30"
    assert data["wake_time"] == "06:30"
    assert data["work_schedule"] == "remote"
    assert data["cleanliness_level"] == "very_clean"
    assert data["noise_tolerance"] == "low"
    assert data["food_preference"] == "vegetarian"
    assert data["social_level"] == "introvert"
    assert data["guest_frequency"] == "rarely"
    assert data["pets_allowed"] is False
    assert 0 <= data["compatibility_score"] <= 100
    assert data["compatibility_score"] > 0
    assert "category_scores" in data
    assert "matched_factors" in data
    assert "conflict_factors" in data


def test_roommate_details_not_found(client):
    current_headers = create_user(
        client,
        "details3@example.com",
        "Current User",
    )
    create_lifestyle_profile(client, current_headers)

    response = client.get(
        "/api/matching/9999",
        headers=current_headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Roommate not found."


def test_cannot_view_self_as_roommate(client):
    headers = create_user(
        client,
        "details4@example.com",
        "Current User",
    )
    profile_response = create_lifestyle_profile(client, headers)
    user_id = profile_response.json()["user_id"]

    response = client.get(
        f"/api/matching/{user_id}",
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "You cannot view yourself as a roommate match."
    )


def test_roommate_details_requires_current_user_profile(client):
    headers = create_user(
        client,
        "details5@example.com",
        "Current User",
    )

    response = client.get(
        "/api/matching/2",
        headers=headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Please create your lifestyle profile first."
    )

def test_matching_filters_by_budget_overlap(client):
    headers = create_user(client, "budget_user@test.com", "Budget User")
    create_lifestyle_profile(client, headers)

    candidate1 = create_user(client, "budget1@test.com", "Overlapping Budget")
    create_lifestyle_profile(
        client, candidate1,
        budget_min=8000,
        budget_max=12000,
    )

    candidate2 = create_user(client, "budget2@test.com", "Non Overlapping Budget")
    create_lifestyle_profile(
        client, candidate2,
        budget_min=15000,
        budget_max=20000,
    )

    response = client.get(
        "/api/matching/?budget_min=9000&budget_max=11000",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Overlapping Budget" in names
    assert "Non Overlapping Budget" not in names


def test_matching_filters_by_sleep_time(client):
    headers = create_user(client, "sleep_user@test.com", "Sleep User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "sleep1@test.com", "Night Sleeper")
    create_lifestyle_profile(client, candidate, sleep_time="02:00")

    response = client.get(
        "/api/matching/?sleep_time=02:00",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Night Sleeper" in names


def test_matching_filters_by_food_preference(client):
    headers = create_user(client, "food_user@test.com", "Food User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "food1@test.com", "Vegan User")
    create_lifestyle_profile(
        client, candidate,
        food_preference="vegan",
    )

    response = client.get(
        "/api/matching/?food_preference=vegan",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Vegan User" in names


def test_matching_filters_by_cleanliness(client):
    headers = create_user(client, "clean_user@test.com", "Clean User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "clean1@test.com", "Very Clean User")
    create_lifestyle_profile(
        client, candidate,
        cleanliness_level="very_clean",
    )

    response = client.get(
        "/api/matching/?cleanliness_level=very_clean",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Very Clean User" in names


def test_matching_filters_by_noise_tolerance(client):
    headers = create_user(client, "noise_user@test.com", "Noise User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "noise1@test.com", "Low Noise User")
    create_lifestyle_profile(
        client, candidate,
        noise_tolerance="low",
    )

    response = client.get(
        "/api/matching/?noise_tolerance=low",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Low Noise User" in names


def test_matching_filters_by_work_schedule(client):
    headers = create_user(client, "work_user@test.com", "Work User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "work1@test.com", "Remote Worker")
    create_lifestyle_profile(
        client, candidate,
        work_schedule="remote",
    )

    response = client.get(
        "/api/matching/?work_schedule=remote",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Remote Worker" in names


def test_matching_filters_by_social_level(client):
    headers = create_user(client, "social_user@test.com", "Social User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "social1@test.com", "Introvert User")
    create_lifestyle_profile(
        client, candidate,
        social_level="introvert",
    )

    response = client.get(
        "/api/matching/?social_level=introvert",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Introvert User" in names


def test_matching_filters_by_guest_frequency(client):
    headers = create_user(client, "guest_user@test.com", "Guest User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "guest1@test.com", "Frequent Guests")
    create_lifestyle_profile(
        client, candidate,
        guest_frequency="frequently",
    )

    response = client.get(
        "/api/matching/?guest_frequency=frequently",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Frequent Guests" in names


def test_matching_filters_pets_allowed_false(client):
    headers = create_user(client, "pets_user@test.com", "Pets User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "pets1@test.com", "No Pets User")
    create_lifestyle_profile(
        client, candidate,
        pets_allowed=False,
    )

    response = client.get(
        "/api/matching/?pets_allowed=false",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "No Pets User" in names


def test_matching_filters_pets_allowed_true(client):
    headers = create_user(client, "pets2_user@test.com", "Pets User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "pets2@test.com", "Pets Friendly User")
    create_lifestyle_profile(
        client, candidate,
        pets_allowed=True,
    )

    response = client.get(
        "/api/matching/?pets_allowed=true",
        headers=headers,
    )

    assert response.status_code == 200
    names = [m["full_name"] for m in response.json()["matches"]]
    assert "Pets Friendly User" in names


def test_matching_filters_by_minimum_compatibility(client):
    headers = create_user(client, "score_user@test.com", "Score User")
    create_lifestyle_profile(client, headers)

    candidate = create_user(client, "score1@test.com", "Different User")
    create_lifestyle_profile(
        client, candidate,
        sleep_time="04:00",
        wake_time="12:00",
        cleanliness_level="relaxed",
        food_preference="vegan",
        noise_tolerance="high",
        social_level="extrovert",
        guest_frequency="frequently",
        pets_allowed=False,
    )

    response = client.get(
        "/api/matching/?min_compatibility=90",
        headers=headers,
    )

    assert response.status_code == 200

    for match in response.json()["matches"]:
        assert match["compatibility_score"] >= 90


def test_matching_sorts_by_lowest_compatibility(client):
    headers = create_user(client, "sortlow_user@test.com", "Sort User")
    create_lifestyle_profile(client, headers)

    candidate1 = create_user(client, "sortlow1@test.com", "Compatible User")
    create_lifestyle_profile(client, candidate1)

    candidate2 = create_user(client, "sortlow2@test.com", "Different User")
    create_lifestyle_profile(
        client, candidate2,
        sleep_time="04:00",
        wake_time="12:00",
        cleanliness_level="relaxed",
        food_preference="vegan",
        noise_tolerance="high",
        social_level="extrovert",
        guest_frequency="frequently",
        pets_allowed=False,
    )

    response = client.get(
        "/api/matching/?sort=low",
        headers=headers,
    )

    assert response.status_code == 200

    scores = [
        match["compatibility_score"]
        for match in response.json()["matches"]
    ]

    assert scores == sorted(scores)


def test_matching_rejects_invalid_budget_range(client):
    headers = create_user(client, "invalid_budget@test.com", "Invalid Budget")
    create_lifestyle_profile(client, headers)

    response = client.get(
        "/api/matching/?budget_min=15000&budget_max=5000",
        headers=headers,
    )

    assert response.status_code == 422


def test_matching_rejects_invalid_food_preference(client):
    headers = create_user(client, "invalid_food@test.com", "Invalid Food")
    create_lifestyle_profile(client, headers)

    response = client.get(
        "/api/matching/?food_preference=invalid_value",
        headers=headers,
    )

    assert response.status_code == 422

def test_recommendations_require_authentication(client):
    response = client.get("/api/matching/recommendations")

    assert response.status_code == 401


def test_recommendations_require_own_profile(client):
    headers = create_user(
        client,
        "recommend_no_profile@example.com",
        "No Profile User",
    )

    response = client.get(
        "/api/matching/recommendations",
        headers=headers,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Please create your lifestyle profile first."
    )


def test_recommendations_return_highest_compatibility_first(client):
    current_headers = create_user(
        client,
        "recommend_current@example.com",
        "Current User",
    )
    create_lifestyle_profile(client, current_headers)

    best_headers = create_user(
        client,
        "recommend_best@example.com",
        "Best Match",
    )
    create_lifestyle_profile(client, best_headers)

    other_headers = create_user(
        client,
        "recommend_other@example.com",
        "Other Match",
    )
    create_lifestyle_profile(
        client,
        other_headers,
        sleep_time="04:00",
        wake_time="12:00",
        cleanliness_level="relaxed",
        noise_tolerance="high",
        budget_min=15000,
        budget_max=20000,
        social_level="extrovert",
        guest_frequency="frequently",
        food_preference="non_vegetarian",
        pets_allowed=False,
    )

    response = client.get(
        "/api/matching/recommendations",
        headers=current_headers,
    )

    assert response.status_code == 200

    data = response.json()
    matches = data["matches"]

    assert data["total_matches"] == 2
    assert matches[0]["full_name"] == "Best Match"
    assert matches[0]["compatibility_score"] >= (
        matches[1]["compatibility_score"]
    )


def test_recommendations_respect_limit(client):
    current_headers = create_user(
        client,
        "recommend_limit_current@example.com",
        "Current User",
    )
    create_lifestyle_profile(client, current_headers)

    for index in range(3):
        candidate_headers = create_user(
            client,
            f"recommend_limit_{index}@example.com",
            f"Candidate {index}",
        )
        create_lifestyle_profile(client, candidate_headers)

    response = client.get(
        "/api/matching/recommendations?limit=2",
        headers=current_headers,
    )

    assert response.status_code == 200
    assert response.json()["total_matches"] == 2
    assert len(response.json()["matches"]) == 2


def test_recommendations_respect_minimum_compatibility(client):
    current_headers = create_user(
        client,
        "recommend_min_current@example.com",
        "Current User",
    )
    create_lifestyle_profile(client, current_headers)

    candidate_headers = create_user(
        client,
        "recommend_min_candidate@example.com",
        "Different User",
    )
    create_lifestyle_profile(
        client,
        candidate_headers,
        sleep_time="04:00",
        wake_time="12:00",
        cleanliness_level="relaxed",
        noise_tolerance="high",
        budget_min=15000,
        budget_max=20000,
        social_level="extrovert",
        guest_frequency="frequently",
        food_preference="non_vegetarian",
        pets_allowed=False,
    )

    response = client.get(
        "/api/matching/recommendations?min_compatibility=90",
        headers=current_headers,
    )

    assert response.status_code == 200

    for match in response.json()["matches"]:
        assert match["compatibility_score"] >= 90


def test_recommendations_validate_limit(client):
    headers = create_user(
        client,
        "recommend_invalid_limit@example.com",
        "Current User",
    )
    create_lifestyle_profile(client, headers)

    response = client.get(
        "/api/matching/recommendations?limit=100",
        headers=headers,
    )

    assert response.status_code == 422


def test_recommendations_validate_minimum_score(client):
    headers = create_user(
        client,
        "recommend_invalid_score@example.com",
        "Current User",
    )
    create_lifestyle_profile(client, headers)

    response = client.get(
        "/api/matching/recommendations?min_compatibility=150",
        headers=headers,
    )

    assert response.status_code == 422