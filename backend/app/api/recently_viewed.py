from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.recently_viewed import RecentlyViewedResponse
from app.services.recently_viewed import (
    clear_recently_viewed,
    get_recently_viewed,
)

router = APIRouter(
    prefix="/api/recently-viewed",
    tags=["Recently Viewed"],
)


@router.get("/", response_model=list[RecentlyViewedResponse])
def read_recently_viewed(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_recently_viewed(db, current_user.id)


@router.delete("/")
def delete_recently_viewed(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return clear_recently_viewed(db, current_user.id)