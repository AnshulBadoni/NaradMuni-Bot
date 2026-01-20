# config.py
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    DATABASE_URL: str
    DATABASE_SSL: bool = True
    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_PASSWORD: str
    REDIS_SSL: bool = True
    REDIS_QUEUE_NAME: str = "email:queue"

    GMAIL_CREDENTIALS_FILE: str = "credentials.json"
    GMAIL_TOKEN_FILE: str = "token.json"
    GMAIL_SCOPES: List[str] = [
        "https://www.googleapis.com/auth/gmail.readonly"
    ]

    TELEGRAM_BOT_TOKEN: str
    TELEGRAM_CHAT_ID: str

    EMAIL_POLL_INTERVAL: int = 60

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
