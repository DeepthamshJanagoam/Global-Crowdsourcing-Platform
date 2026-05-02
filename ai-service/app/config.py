from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    storage_root: Path = Path(__file__).resolve().parents[2] / "storage"
    model_mode: str = "placeholder"
    base_model: str = "stabilityai/stable-diffusion-xl-base-1.0"

    class Config:
        env_file = ".env"


settings = Settings()
