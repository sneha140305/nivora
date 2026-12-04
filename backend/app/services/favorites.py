from sqlalchemy.orm import Session

from app.models.profile import LifestyleProfile
from app.models.user import User
from app.models.user_block import UserBlock
from app.models.user_favorite import UserFavorite


def is_blocked(db: Session, user_one_id: int, user_two_id: int) -> bool:
    return (
        db.query(UserBlock.id)
        .filter(
            (
                (UserBlock.blocker_id == user_one_id)
                & (UserBlock.blocked_id == user_two_id)
            )
            | (
                (UserBlock.blocker_id == user_two_id)
                & (UserBlock.blocked_id == user_one_id)
            )
        )
        .first()
        is not None
    )


def _build_favorite_response(db: Session, favorite: UserFavorite):
    record = (
        db.query(
            User.full_name,
            User.profile_photo_url,
            LifestyleProfile.city,
            LifestyleProfile.occupation,
            LifestyleProfile.bio,
        )
        .select_from(User)
        .outerjoin(
            LifestyleProfile,
            LifestyleProfile.user_id == User.id,
        )
        .filter(
            User.id == favorite.favorite_user_id,
            User.is_active.is_(True),
        )
        .first()
    )

    if not record:
        raise ValueError("Favorite user not found or inactive.")

    return {
        "id": favorite.id,
        "user_id": favorite.user_id,
        "favorite_user_id": favorite.favorite_user_id,
        "created_at": favorite.created_at,
        "full_name": record.full_name,
        "profile_photo_url": record.profile_photo_url,
        "city": record.city,
        "occupation": record.occupation,
        "bio": record.bio,
    }


def add_favorite(db: Session, user_id: int, favorite_user_id: int):
    if user_id == favorite_user_id:
        raise ValueError("You cannot save your own profile.")

    target = (
        db.query(User)
        .filter(
            User.id == favorite_user_id,
            User.is_active.is_(True),
        )
        .first()
    )

    if not target:
        raise ValueError("User not found or inactive.")

    if is_blocked(db, user_id, favorite_user_id):
        raise ValueError("You cannot save a blocked user.")

    existing = (
        db.query(UserFavorite)
        .filter(
            UserFavorite.user_id == user_id,
            UserFavorite.favorite_user_id == favorite_user_id,
        )
        .first()
    )

    if existing:
        raise ValueError("This user is already in your saved list.")

    favorite = UserFavorite(
        user_id=user_id,
        favorite_user_id=favorite_user_id,
    )

    db.add(favorite)
    db.commit()
    db.refresh(favorite)

    return _build_favorite_response(db, favorite)


def remove_favorite(db: Session, user_id: int, favorite_user_id: int):
    favorite = (
        db.query(UserFavorite)
        .filter(
            UserFavorite.user_id == user_id,
            UserFavorite.favorite_user_id == favorite_user_id,
        )
        .first()
    )

    if not favorite:
        raise ValueError("This user is not in your saved list.")

    db.delete(favorite)
    db.commit()

    return {"message": "Saved roommate removed successfully."}


def get_favorites(db: Session, user_id: int):
    favorites = (
        db.query(UserFavorite)
        .join(User, User.id == UserFavorite.favorite_user_id)
        .filter(
            UserFavorite.user_id == user_id,
            User.is_active.is_(True),
        )
        .order_by(UserFavorite.created_at.desc())
        .all()
    )

    return [_build_favorite_response(db, favorite) for favorite in favorites]
