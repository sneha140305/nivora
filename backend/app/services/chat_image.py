import io

import cloudinary
import cloudinary.uploader
from fastapi import HTTPException, UploadFile, status

from app.services.profile_photo import (
    ALLOWED_CONTENT_TYPES,
    MAX_PHOTO_SIZE,
    configure_cloudinary,
)


def validate_image(content: bytes, content_type: str):
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG, and WEBP images are allowed.",
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="The uploaded image is empty.",
        )

    if len(content) > MAX_PHOTO_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Image size must not exceed 5 MB.",
        )

    valid_signatures = {
        "image/jpeg": lambda data: data.startswith(b"\xff\xd8\xff"),
        "image/png": lambda data: data.startswith(
            b"\x89PNG\r\n\x1a\n"
        ),
        "image/webp": lambda data: (
            len(data) >= 12
            and data[:4] == b"RIFF"
            and data[8:12] == b"WEBP"
        ),
    }

    if not valid_signatures[content_type](content):
        raise HTTPException(
            status_code=400,
            detail="Invalid image file.",
        )


async def upload_chat_image(file: UploadFile):
    content = await file.read()

    validate_image(content, file.content_type or "")

    configure_cloudinary()

    try:
        result = cloudinary.uploader.upload(
            io.BytesIO(content),
            folder="nivora/chat_images",
            resource_type="image",
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to upload image. Please try again.",
        ) from exc

    return result["secure_url"]