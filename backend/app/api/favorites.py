from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.favorite import UserFavoriteResponse
from app.services.favorites import (
    add_favorite,
    get_favorites,
    remove_favorite,
)

router = APIRouter(
    prefix="/api/favorites",
    tags=["Favorites"],
)


@router.post(
    "/{user_id}",
    response_model=UserFavoriteResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_favorite(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return add_favorite(db, current_user.id, user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.delete("/{user_id}")
def delete_favorite(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return remove_favorite(db, current_user.id, user_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[UserFavoriteResponse],
)
def read_favorites(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_favorites(db, current_user.id)