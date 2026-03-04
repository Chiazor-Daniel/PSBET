"""
Email Service
Handles all email notifications using SendGrid
"""
import logging
from typing import Optional
from datetime import datetime, timezone
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending email notifications"""
    
    @staticmethod
    def _get_email_template(title: str, body: str, cta_text: str = "", cta_url: str = "") -> str:
        """Generate HTML email template"""
        cta_html = ""
        if cta_text and cta_url:
            cta_html = f"""
            <div style="text-align: center; margin: 30px 0;">
                <a href="{cta_url}" style="background-color: #CCFF00; color: #000000; padding: 12px 30px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block;">
                    {cta_text}
                </a>
            </div>
            """
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
        </head>
        <body style="font-family: Arial, sans-serif; background-color: #000000; color: #FFFFFF; margin: 0; padding: 0;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: #1A1A1A; border-radius: 8px;">
                <div style="text-align: center; padding: 20px 0; border-bottom: 2px solid #CCFF00;">
                    <h1 style="color: #CCFF00; margin: 0;">PSBET</h1>
                    <p style="color: #888888; margin: 5px 0;">PlayStation Betting Arena</p>
                </div>
                <div style="padding: 30px 20px;">
                    <h2 style="color: #CCFF00;">{title}</h2>
                    {body}
                    {cta_html}
                </div>
                <div style="text-align: center; padding: 20px; border-top: 1px solid #333333; color: #666666; font-size: 12px;">
                    <p>© 2026 PSBET. All rights reserved.</p>
                    <p>This is an automated message, please do not reply.</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    @staticmethod
    def send_email(to_email: str, subject: str, html_content: str) -> bool:
        """Mock send email - just logs the email for testing"""
        logger.info(f" [MOCK EMAIL] To: {to_email}")
        logger.info(f" [MOCK EMAIL] Subject: {subject}")
        logger.info(f" [MOCK EMAIL] Content length: {len(html_content)} characters")
        return True
    
    @classmethod
    async def send_registration_email(cls, user_email: str, username: str) -> bool:
        """Send welcome email after registration"""
        body = f"""
        <p>Hi {username},</p>
        <p style="font-size: 18px;">Welcome to PSBET! 🎮</p>
        <p>Your account has been successfully created.</p>
        <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
            <p><strong>Username:</strong> {username}</p>
            <p><strong>Email:</strong> {user_email}</p>
        </div>
        <p>You can now:</p>
        <ul style="color: #CCFF00;">
            <li>Create or join 1v1 matches</li>
            <li>Enter tournaments</li>
            <li>Deposit funds via Card or Crypto</li>
        </ul>
        <p>Good luck and have fun!</p>
        """
        html = cls._get_email_template(
            "🎮 Welcome to PSBET!",
            body,
            "Start Playing",
            f"{settings.FRONTEND_URL}/dashboard"
        )
        return cls.send_email(user_email, "Welcome to PSBET!", html)
    
    @classmethod
    async def send_login_notification(cls, user_email: str, username: str) -> bool:
        """Send email notification when user logs in"""
        login_time = datetime.now(timezone.utc).strftime("%B %d, %Y at %H:%M UTC")
        body = f"""
        <p>Hi {username},</p>
        <p>We noticed a new login to your PSBET account.</p>
        <div style="background-color: #0A0A0A; padding: 15px; border-radius: 4px; margin: 20px 0;">
            <p><strong>Time:</strong> {login_time}</p>
            <p><strong>Account:</strong> {user_email}</p>
        </div>
        <p style="color: #FF3B30;">If this wasn't you, please change your password immediately!</p>
        """
        html = cls._get_email_template(
            "🔐 New Login Detected",
            body,
            "Go to Account",
            f"{settings.FRONTEND_URL}/profile"
        )
        return cls.send_email(user_email, "PSBET: New login to your account", html)
    
    @classmethod
    async def send_password_reset_email(cls, to_email: str, reset_token: str) -> bool:
        """Send password reset email"""
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
        body = f"""
        <p>You requested to reset your password.</p>
        <p>Click the button below to reset your password:</p>
        <div style="text-align: center; margin: 30px 0;">
            <a href="{reset_url}" style="background-color: #CCFF00; color: #000000; padding: 12px 30px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block;">
                Reset Password
            </a>
        </div>
        <p style="color: #888888; font-size: 14px;">This link will expire in 1 hour.</p>
        <p style="color: #888888; font-size: 14px;">If you didn't request this, please ignore this email.</p>
        """
        html = cls._get_email_template("Reset Your PSBET Password", body)
        return cls.send_email(to_email, "Reset Your PSBET Password", html)

