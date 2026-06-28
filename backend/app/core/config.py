from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "PrizeDraw Backend"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./prizedraw.db"
    allowed_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"


settings = Settings()
