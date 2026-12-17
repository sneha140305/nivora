from datetime import datetime

from pydantic import BaseModel


class RecentlyViewedResponse(BaseModel):
    user_id: int
    full_name: str
    profile_photo_url: str | None = None
    city: str | None = None
    occupation: str | None = None
    bio: str | None = None
    budget_min: int | None = None
    budget_max: int | None = None
    viewed_at: datetime