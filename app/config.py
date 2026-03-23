


import os
from dotenv import load_dotenv
from typing import List

# -------------------- Load .env  --------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")

if not os.path.exists(ENV_PATH):
    raise FileNotFoundError(f".env file not found at {ENV_PATH}")

load_dotenv(dotenv_path=ENV_PATH, override=True)


class Settings:
    """Application configuration (strict + safe)"""

    def __init__(self):
        # -------------------- Database --------------------
        self.DATABASE_URL: str = self._required("DATABASE_URL")

        # -------------------- JWT --------------------
        self.SECRET_KEY: str = self._required("SECRET_KEY")
        self.ALGORITHM: str = self._get("ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_MINUTES: int = self._int_required("ACCESS_TOKEN_EXPIRE_MINUTES")
        self.REFRESH_TOKEN_EXPIRE_DAYS: int = self._int_required("REFRESH_TOKEN_EXPIRE_DAYS")

        # -------------------- OTP --------------------
        self.OTP_EXPIRE_MINUTES: int = self._int_required("OTP_EXPIRE_MINUTES")
        self.OTP_LENGTH: int = self._int_required("OTP_LENGTH")

        # -------------------- SMS --------------------
        self.MOCK_SMS: bool = self._bool("MOCK_SMS", True)
        self.SMS_PROVIDER: str = self._get("SMS_PROVIDER", "mock")

        # -------------------- App --------------------
        self.APP_NAME: str = self._get("APP_NAME", "OTP Auth System")
        self.DEBUG: bool = self._bool("DEBUG", True)
        self.ENVIRONMENT: str = self._get("ENVIRONMENT", "development")
        self.LOG_LEVEL: str = self._get("LOG_LEVEL", "INFO")

        # -------------------- CORS --------------------
        self.ALLOWED_ORIGINS: List[str] = self._list(
            "ALLOWED_ORIGINS",
            ["http://localhost:3000", "http://localhost:8000"]
        )

        # -------------------- Debug Check --------------------
        print(" ENV LOADED:", self.ACCESS_TOKEN_EXPIRE_MINUTES)

    # ==================== Helpers ====================




    def _get(self, key: str, default=None) -> str:
        return os.getenv(key, default)

    def _required(self, key: str) -> str:
        value = os.getenv(key)
        if value is None:
            raise ValueError(f"{key} is missing in .env")
        return value

    def _int_required(self, key: str) -> int:
        value = os.getenv(key)
        if value is None:
            raise ValueError(f"{key} is missing in .env")
        return int(value)

    def _bool(self, key: str, default: bool) -> bool:
        return os.getenv(key, str(default)).lower() in ("true", "1", "yes")

    def _list(self, key: str, default: List[str]) -> List[str]:
        value = os.getenv(key)
        if not value:
            return default
        return [item.strip() for item in value.split(",") if item.strip()]


# -------------------- Singleton --------------------
settings = Settings()