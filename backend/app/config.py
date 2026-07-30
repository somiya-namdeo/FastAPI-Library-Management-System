from pathlib import Path
from pydantic_settings import BaseSettings

# Resolve paths dynamically to support running from different folders
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    PORT: int = 8000
    HOST: str = "127.0.0.1"
    DATABASE_URL: str = ""
    JWT_SECRET_KEY: str = (
        "e5c898cda3d179379893d5c5a78c93b3f2e1a3b4c5d6e7f8a9b0c1d2e3f4a5b6"
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    FINE_RATE_PER_DAY: float = 10.00
    DEFAULT_BORROW_DAYS: int = 14

    class Config:
        env_file = str(ENV_FILE)
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
