import smtplib
from email.message import EmailMessage

from app.core.config import (
    FRONTEND_URL,
    SMTP_FROM_EMAIL,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_USERNAME,
)


def send_verification_email(
    email: str,
    full_name: str,
    token: str,
) -> None:
    if not all([
        SMTP_USERNAME,
        SMTP_PASSWORD,
        SMTP_FROM_EMAIL,
    ]):
        raise RuntimeError("Email service is not configured")

    verification_link = (
        f"{FRONTEND_URL}/verify-email?token={token}"
    )

    message = EmailMessage()

    message["Subject"] = "Verify your NIVORA account"
    message["From"] = SMTP_FROM_EMAIL
    message["To"] = email

    message.set_content(
        f"""
Hello {full_name},

Welcome to NIVORA!

Please verify your email address by clicking the link below:

{verification_link}

This verification link expires in 24 hours.

If you did not create this account, you can ignore this email.

Regards,
Team NIVORA
"""
    )

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(message)

def send_password_reset_email(
    email: str,
    full_name: str,
    token: str,
) -> None:
    if not all([
        SMTP_USERNAME,
        SMTP_PASSWORD,
        SMTP_FROM_EMAIL,
    ]):
        raise RuntimeError("Email service is not configured")

    reset_link = (
        f"{FRONTEND_URL}/reset-password?token={token}"
    )

    message = EmailMessage()

    message["Subject"] = "Reset your NIVORA password"
    message["From"] = SMTP_FROM_EMAIL
    message["To"] = email

    message.set_content(
        f"""
Hello {full_name},

We received a request to reset your NIVORA account password.

Click the link below to create a new password:

{reset_link}

This link expires in 30 minutes and can only be used once.

If you did not request a password reset, you can ignore this email.

Regards,
Team NIVORA
"""
    )

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(message)

def send_connection_request_email(
    email: str,
    full_name: str,
    sender_name: str,
) -> None:
    if not all([SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM_EMAIL]):
        raise RuntimeError("Email service is not configured")

    message = EmailMessage()
    message["Subject"] = "You have a new connection request on NIVORA"
    message["From"] = SMTP_FROM_EMAIL
    message["To"] = email

    message.set_content(
        f"""
Hello {full_name},

{sender_name} wants to connect with you on NIVORA!

Visit your connections page to review the request:

{FRONTEND_URL}/connections

Find your rhythm with the right people.

Regards,
Team NIVORA
"""
    )

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(message)


def send_connection_accepted_email(
    email: str,
    full_name: str,
    accepter_name: str,
) -> None:
    if not all([SMTP_USERNAME, SMTP_PASSWORD, SMTP_FROM_EMAIL]):
        raise RuntimeError("Email service is not configured")

    message = EmailMessage()
    message["Subject"] = "Your NIVORA connection request was accepted!"
    message["From"] = SMTP_FROM_EMAIL
    message["To"] = email

    message.set_content(
        f"""
Hello {full_name},

Good news! {accepter_name} has accepted your connection request.

You can now start a conversation on NIVORA:

{FRONTEND_URL}/messages

Your space. Your rhythm. Your people.

Regards,
Team NIVORA
"""
    )

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
        server.starttls()
        server.login(SMTP_USERNAME, SMTP_PASSWORD)
        server.send_message(message)