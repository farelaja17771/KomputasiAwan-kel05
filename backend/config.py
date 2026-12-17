import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")  # tidak menimpa variabel yang sudah ada di environment


def _bool(value: str) -> bool:
    return str(value).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    def __init__(self):
        self.APP_ENV = os.getenv("APP_ENV", "development").lower()
        self.is_dev = self.APP_ENV == "development"
        self.HOST = os.getenv("HOST", "0.0.0.0")
        self.PORT = int(os.getenv("PORT", "8000"))
        self.CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]
        self.DATABASE_URL = os.getenv("DATABASE_URL", "")
        self.AUTO_CREATE_TABLES = _bool(os.getenv("AUTO_CREATE_TABLES", "true"))
        self.ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")
        self.ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
        self.SEED_DEMO_USER = _bool(os.getenv("SEED_DEMO_USER", "false"))
        self.DEMO_EMAIL = os.getenv("DEMO_EMAIL", "")
        self.DEMO_PASSWORD = os.getenv("DEMO_PASSWORD", "")
        required = ["DATABASE_URL", "ADMIN_EMAIL", "ADMIN_PASSWORD"]
        if self.SEED_DEMO_USER:
            required += ["DEMO_EMAIL", "DEMO_PASSWORD"]
        for name in required:
            if not getattr(self, name):
                raise RuntimeError(f"{name} wajib diisi di environment atau file .env")


settings = Settings()