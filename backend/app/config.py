from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "RelayGrid"
    database_url: str = "postgresql+psycopg://relaygrid:relaygrid@localhost:55432/relaygrid"
    app_secret: str = "local-development-only"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
