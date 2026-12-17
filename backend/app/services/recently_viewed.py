from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.profile import LifestyleProfile
from app.models.recently_viewed import RecentlyViewed
from app.models.user import User
from app.models.user_block import UserBlock


def record_profile_view(
    db: Session,
    viewer_id: int,
    viewed_user_id: int,
):
    record = (
        db.query(RecentlyViewed)
        .filter(
            RecentlyViewed.viewer_id == viewer_id,
            RecentlyViewed.viewed_user_id == viewed_user_id,
        )
        .first()
    )

    if record:
        record.viewed_at = datetime.now(UTC)
    else:
        record = RecentlyViewed(
            viewer_id=viewer_id,
            viewed_user_id=viewed_user_id,
        )
        db.add(record)

    db.commit()
    db.refresh(record)

    return record


def get_recently_viewed(
    db: Session,
    viewer_id: int,
    limit: int = 20,
):
    blocked_user_ids = (
        db.query(UserBlock.blocked_id)
        .filter(UserBlock.blocker_id == viewer_id)
        .union(
            db.query(UserBlock.blocker_id).filter(
                UserBlock.blocked_id == viewer_id
            )
        )
    )

    records = (
        db.query(RecentlyViewed, User, LifestyleProfile)
        .join(
            User,
            User.id == RecentlyViewed.viewed_user_id,
        )
        .outerjoin(
            LifestyleProfile,
            LifestyleProfile.user_id == User.id,
        )
        .filter(
            RecentlyViewed.viewer_id == viewer_id,
            User.is_active.is_(True),
            User.id != viewer_id,
            User.id.notin_(blocked_user_ids),
        )
        .order_by(RecentlyViewed.viewed_at.desc())
        .limit(limit)
        .all()
    )

    return [
        {
            "user_id": user.id,
            "full_name": user.full_name,
            "profile_photo_url": user.profile_photo_url,
            "city": profile.city if profile else None,
            "occupation": profile.occupation if profile else None,
            "bio": profile.bio if profile else None,
            "budget_min": profile.budget_min if profile else None,
            "budget_max": profile.budget_max if profile else None,
            "viewed_at": record.viewed_at,
        }
        for record, user, profile in records
    ]


def clear_recently_viewed(db: Session, viewer_id: int):
    db.query(RecentlyViewed).filter(
        RecentlyViewed.viewer_id == viewer_id
    ).delete(synchronize_session=False)

    db.commit()

    return {"message": "Recently viewed history cleared successfully."}