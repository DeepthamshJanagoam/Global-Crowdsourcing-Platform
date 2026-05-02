from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    project_name: str = "Global Textile Crowdsourcing API"
    ai_service_url: str = "http://127.0.0.1:8001"
    storage_root: Path = Path(__file__).resolve().parents[2] / "storage"
    database_url: str = "sqlite:///./dev.db"
    jwt_secret_key: str = "change-this-secret-before-deployment"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    class Config:
        env_file = ".env"


settings = Settings()
