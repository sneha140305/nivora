from sqlalchemy import inspect, text

from app.database.session import engine


def migrate_profile_photo_columns():
    inspector = inspect(engine)

    if "users" not in inspector.get_table_names():
        return

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    with engine.begin() as connection:
        if "profile_photo_url" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN profile_photo_url VARCHAR(500)"
                )
            )

        if "profile_photo_public_id" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN profile_photo_public_id VARCHAR(255)"
                )
            )

        if "token_version" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0"
                )
            )

        if "last_seen_at" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN last_seen_at DATETIME"
                )
            )

def migrate_message_image_column():
    inspector = inspect(engine)

    if "messages" not in inspector.get_table_names():
        return

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("messages")
    }

    if "image_url" not in existing_columns:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE messages "
                    "ADD COLUMN image_url VARCHAR(500)"
                )
            )

def migrate_user_email_verification_columns():
    inspector = inspect(engine)

    if "users" not in inspector.get_table_names():
        return

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    with engine.begin() as connection:
        if "email_verified" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT 1"
                )
            )

        if "verification_token_hash" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN verification_token_hash VARCHAR(64)"
                )
            )

        if "verification_token_expires_at" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN verification_token_expires_at DATETIME"
                )
            )

def migrate_user_password_reset_columns():
    inspector = inspect(engine)

    if "users" not in inspector.get_table_names():
        return

    existing_columns = {
        column["name"]
        for column in inspector.get_columns("users")
    }

    with engine.begin() as connection:
        if "password_reset_token_hash" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN password_reset_token_hash VARCHAR(64)"
                )
            )

        if "password_reset_token_expires_at" not in existing_columns:
            connection.execute(
                text(
                    "ALTER TABLE users "
                    "ADD COLUMN password_reset_token_expires_at DATETIME"
                )
            )