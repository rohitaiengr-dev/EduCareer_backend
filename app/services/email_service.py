"""SMTP email delivery for account recovery codes."""
import smtplib
from email.message import EmailMessage
from ..config import settings

def smtp_configured() -> bool:
    """Return whether the minimum SMTP settings are present."""
    return bool(settings.smtp_host and settings.smtp_from_email and settings.smtp_username and settings.smtp_password)

def send_password_otp(recipient: str, otp: str) -> None:
    """Send a short-lived password reset code without logging it."""
    message=EmailMessage()
    message["Subject"]="Your EduCareer password reset code"
    message["From"]=settings.smtp_from_email
    message["To"]=recipient
    message.set_content(f"Your EduCareer password reset code is {otp}. It expires in 10 minutes. If you did not request this, you can ignore this email.")
    if settings.smtp_use_ssl:
        with smtplib.SMTP_SSL(settings.smtp_host,settings.smtp_port,timeout=15) as server:
            if settings.smtp_username: server.login(settings.smtp_username,settings.smtp_password)
            server.send_message(message)
    else:
        with smtplib.SMTP(settings.smtp_host,settings.smtp_port,timeout=15) as server:
            if settings.smtp_use_starttls: server.starttls()
            if settings.smtp_username: server.login(settings.smtp_username,settings.smtp_password)
            server.send_message(message)
