from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore")

    app_name: str = "TG Boiler Big Backend"
    debug: bool = False
    timezone: str = Field(default="Europe/Warsaw", validation_alias="TZ")

    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/tg_boiler_big"

    # Worker kolejki zadań w procesie API. False = zadania wykonuje osobny proces `worker`.
    embed_worker: bool = True
    worker_concurrency: int = 4

    host: str = "127.0.0.1"
    port: int = 8000


settings = Settings()
