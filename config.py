import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    FROM_EMAIL = os.getenv("FROM_EMAIL")
    EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD")


class EmailTemplates:
    @staticmethod
    def reset_password(username: str, url: str, minutes: int) -> str:
        return (
            f"Hi {username},\n\n"
            "We received a request to reset the password for your CareerCanvas account.\n"
            "To reset your password, open the link below:\n\n"
            f"{url}\n\n"
            f"This link is valid for {minutes} minutes. Please do not share it with anyone.\n"
            "If you did not request a password reset, you can safely ignore this email.\n\n"
            "Best regards,\nCareerCanvas Team"
        )

    @staticmethod
    def registration_otp(username: str, otp: str, minutes: int = 3) -> str:
        return (
            f"Hi {username},\n\n"
            "Welcome to CareerCanvas!\n"
            "To complete your registration, use the code below:\n\n"
            f"Your code is: {otp}\n\n"
            f"This code is valid for {minutes} minutes. Please do not share it with anyone.\n"
            "If you did not request this registration, you can safely ignore this email.\n\n"
            "Best regards,\nCareerCanvas Team"
        )