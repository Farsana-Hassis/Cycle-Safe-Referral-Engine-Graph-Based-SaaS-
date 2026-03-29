from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/referral_db"
    redis_url: str = "redis://localhost:6379/1"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    reward_depth: int = 3
    reward_level_1: float = 50.00
    reward_level_2: float = 20.00
    reward_level_3: float = 10.00
    velocity_limit: int = 10

    class Config:
        env_file = ".env"

settings = Settings()
