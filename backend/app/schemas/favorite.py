from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserFavoriteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    favorite_user_id: int
    created_at: datetime
    full_name: str
    profile_photo_url: str | None = None
    city: str | None = None
    occupation: str | None = None
    bio: str | None = None