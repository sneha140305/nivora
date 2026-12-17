from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.profile import LifestyleProfile
from app.models.user import User
from app.models.user_block import UserBlock
from app.schemas.matching import (
    MatchingResponse,
    RoommateDetailResponse,
    RoommateMatch,
)
from app.services.matching import calculate_compatibility
from app.services.recently_viewed import record_profile_view
from app.services.safety import is_blocked

router = APIRouter(
    prefix="/api/matching",
    tags=["Roommate Matching"],
)


@router.get("/", response_model=MatchingResponse)
def discover_roommates(
    city: str | None = Query(default=None, min_length=1, max_length=100),
    budget_min: int | None = Query(default=None, ge=0),
    budget_max: int | None = Query(default=None, ge=0),
    sleep_time: str | None = Query(default=None),
    food_preference: Literal[
        "vegetarian",
        "non_vegetarian",
        "vegan",
        "eggetarian",
        "no_preference",
    ] | None = Query(default=None),
    cleanliness_level: Literal[
        "very_clean",
        "moderate",
        "relaxed",
    ] | None = Query(default=None),
    noise_tolerance: Literal[
        "low",
        "medium",
        "high",
    ] | None = Query(default=None),
    work_schedule: Literal[
        "day_shift",
        "night_shift",
        "flexible",
        "remote",
        "not_applicable",
    ] | None = Query(default=None),
    social_level: Literal[
        "introvert",
        "balanced",
        "extrovert",
    ] | None = Query(default=None),
    guest_frequency: Literal[
        "rarely",
        "sometimes",
        "frequently",
    ] | None = Query(default=None),
    pets_allowed: bool | None = Query(default=None),
    min_compatibility: float = Query(default=0, ge=0, le=100),
    sort: Literal["high", "low"] = Query(default="high"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if (
        budget_min is not None
        and budget_max is not None
        and budget_min > budget_max
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Minimum budget cannot exceed maximum budget.",
        )

    current_profile = (
        db.query(LifestyleProfile)
        .filter(LifestyleProfile.user_id == current_user.id)
        .first()
    )

    if not current_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Please create your lifestyle profile first.",
        )

    target_city = city.strip() if city else current_profile.city

    if target_city is not None and not target_city:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="City cannot be empty.",
        )

    blocked_user_ids = (
        db.query(UserBlock.blocked_id)
        .filter(UserBlock.blocker_id == current_user.id)
        .union(
            db.query(UserBlock.blocker_id).filter(
                UserBlock.blocked_id == current_user.id
            )
        )
    )

    query = (
        db.query(User, LifestyleProfile)
        .join(
            LifestyleProfile,
            LifestyleProfile.user_id == User.id,
        )
        .filter(
            User.id != current_user.id,
            User.is_active.is_(True),
            User.id.notin_(blocked_user_ids),
        )
    )

    # City filter
    if target_city:
        query = query.filter(
            func.lower(LifestyleProfile.city) == target_city.lower()
        )

    # Budget overlap filter
    if budget_min is not None:
        query = query.filter(
            LifestyleProfile.budget_max >= budget_min
        )

    if budget_max is not None:
        query = query.filter(
            LifestyleProfile.budget_min <= budget_max
        )

    # Lifestyle filters
    profile_filters = {
        "sleep_time": sleep_time,
        "food_preference": food_preference,
        "cleanliness_level": cleanliness_level,
        "noise_tolerance": noise_tolerance,
        "work_schedule": work_schedule,
        "social_level": social_level,
        "guest_frequency": guest_frequency,
        "pets_allowed": pets_allowed,
    }

    for field, value in profile_filters.items():
        if value is not None:
            query = query.filter(
                getattr(LifestyleProfile, field) == value
            )

    candidates = query.all()

    matches = []

    for candidate_user, candidate_profile in candidates:
        result = calculate_compatibility(
            current_profile,
            candidate_profile,
        )

        score = result["compatibility_score"]

        if score is None or score < min_compatibility:
            continue

        matches.append(
            RoommateMatch(
                user_id=candidate_user.id,
                full_name=candidate_user.full_name,
                profile_photo_url=candidate_user.profile_photo_url,
                city=candidate_profile.city,
                occupation=candidate_profile.occupation,
                bio=candidate_profile.bio,
                budget_min=candidate_profile.budget_min,
                budget_max=candidate_profile.budget_max,
                sleep_time=candidate_profile.sleep_time,
                wake_time=candidate_profile.wake_time,
                cleanliness_level=candidate_profile.cleanliness_level,
                food_preference=candidate_profile.food_preference,
                compatibility_score=score,
                category_scores=result["category_scores"],
                matched_factors=result["matched_factors"],
                conflict_factors=result["conflict_factors"],
                message=result["message"],
                category_weights=result["category_weights"],
            )
        )

    # Compatibility sorting
    matches.sort(
        key=lambda match: match.compatibility_score,
        reverse=(sort == "high"),
    )

    return MatchingResponse(
        total_matches=len(matches),
        matches=matches,
    )
@router.get("/recommendations", response_model=MatchingResponse)
def get_personalized_recommendations(
    limit: int = Query(default=6, ge=1, le=20),
    min_compatibility: float = Query(default=50, ge=0, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Return personalized roommate recommendations
    ranked by lifestyle compatibility.
    """

    current_profile = (
        db.query(LifestyleProfile)
        .filter(LifestyleProfile.user_id == current_user.id)
        .first()
    )

    if not current_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Please create your lifestyle profile first.",
        )

    blocked_user_ids = (
        db.query(UserBlock.blocked_id)
        .filter(UserBlock.blocker_id == current_user.id)
        .union(
            db.query(UserBlock.blocker_id).filter(
                UserBlock.blocked_id == current_user.id
            )
        )
    )

    candidates = (
        db.query(User, LifestyleProfile)
        .join(
            LifestyleProfile,
            LifestyleProfile.user_id == User.id,
        )
        .filter(
            User.id != current_user.id,
            User.is_active.is_(True),
            User.id.notin_(blocked_user_ids),
        )
        .all()
    )

    recommendations = []

    for candidate_user, candidate_profile in candidates:
        result = calculate_compatibility(
            current_profile,
            candidate_profile,
        )

        score = result["compatibility_score"]

        if score is None or score < min_compatibility:
            continue

        recommendations.append(
            RoommateMatch(
                user_id=candidate_user.id,
                full_name=candidate_user.full_name,
                profile_photo_url=candidate_user.profile_photo_url,
                city=candidate_profile.city,
                occupation=candidate_profile.occupation,
                bio=candidate_profile.bio,
                budget_min=candidate_profile.budget_min,
                budget_max=candidate_profile.budget_max,
                sleep_time=candidate_profile.sleep_time,
                wake_time=candidate_profile.wake_time,
                cleanliness_level=candidate_profile.cleanliness_level,
                food_preference=candidate_profile.food_preference,
                compatibility_score=score,
                category_scores=result["category_scores"],
                matched_factors=result["matched_factors"],
                conflict_factors=result["conflict_factors"],
                message=result["message"],
                category_weights=result["category_weights"],
            )
        )

    recommendations.sort(
        key=lambda match: match.compatibility_score,
        reverse=True,
    )

    recommendations = recommendations[:limit]

    return MatchingResponse(
        total_matches=len(recommendations),
        matches=recommendations,
    )

@router.get("/{user_id}", response_model=RoommateDetailResponse)
def get_roommate_details(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_profile = (
        db.query(LifestyleProfile)
        .filter(LifestyleProfile.user_id == current_user.id)
        .first()
    )

    if not current_profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Please create your lifestyle profile first.",
        )

    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot view yourself as a roommate match.",
        )

    if is_blocked(db, current_user.id, user_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roommate not found.",
        )

    result = (
        db.query(User, LifestyleProfile)
        .join(
            LifestyleProfile,
            LifestyleProfile.user_id == User.id,
        )
        .filter(
            User.id == user_id,
            User.is_active.is_(True),
        )
        .first()
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Roommate not found.",
        )

    roommate, profile = result

    compatibility = calculate_compatibility(
        current_profile,
        profile,
    )

    if compatibility["compatibility_score"] is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Insufficient information to calculate compatibility.",
        )

    record_profile_view(
        db,
        current_user.id,
        roommate.id,
    )

    return RoommateDetailResponse(
        user_id=roommate.id,
        full_name=roommate.full_name,
        profile_photo_url=roommate.profile_photo_url,
        city=profile.city,
        occupation=profile.occupation,
        bio=profile.bio,
        budget_min=profile.budget_min,
        budget_max=profile.budget_max,
        sleep_time=profile.sleep_time,
        wake_time=profile.wake_time,
        work_schedule=profile.work_schedule,
        cleanliness_level=profile.cleanliness_level,
        noise_tolerance=profile.noise_tolerance,
        food_preference=profile.food_preference,
        social_level=profile.social_level,
        guest_frequency=profile.guest_frequency,
        pets_allowed=profile.pets_allowed,
        compatibility_score=compatibility["compatibility_score"],
        category_scores=compatibility["category_scores"],
        matched_factors=compatibility["matched_factors"],
        conflict_factors=compatibility["conflict_factors"],
        message=compatibility["message"],
        category_weights=compatibility["category_weights"],
    )