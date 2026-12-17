from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.connections import router as connections_router
from app.api.favorites import router as favorites_router
from app.api.matching import router as matching_router
from app.api.messages import router as messages_router
from app.api.notifications import router as notifications_router
from app.api.presence import router as presence_router
from app.api.profile import router as profile_router
from app.api.safety import router as safety_router
from app.api.typing import router as typing_router
from app.api.websocket import router as websocket_router
from app.database.base import Base
from app.database.migrations import (
    migrate_message_image_column,
    migrate_profile_photo_columns,
    migrate_user_email_verification_columns,
    migrate_user_password_reset_columns,
)
from app.database.session import engine
from app.models import (  # noqa: F401
    LifestyleProfile,
    Notification,
    User,
    UserFavorite,
    RecentlyViewed
)
from app.api.recently_viewed import router as recently_viewed_router

# Create database tables
Base.metadata.create_all(bind=engine)
migrate_profile_photo_columns()
migrate_message_image_column()
migrate_user_email_verification_columns()
migrate_user_password_reset_columns()

app = FastAPI(
    title="NIVORA API",
    description="Lifestyle-Based Smart Roommate Matching Platform",
    version="1.0.0",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register authentication routes
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(matching_router)
app.include_router(connections_router)
app.include_router(messages_router)
app.include_router(notifications_router)
app.include_router(safety_router)
app.include_router(presence_router)
app.include_router(typing_router)
app.include_router(favorites_router)
app.include_router(websocket_router)
app.include_router(recently_viewed_router)

@app.get("/")
def home():
    return {
        "message": "Welcome to NIVORA API",
        "status": "running",
    }

@app.get("/health")
def health():
    return {"status": "healthy"}
