from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    ENV: str = "local"
    LOG_LEVEL: str = "INFO"

    OPENAI_API_KEY: str
    OPENAI_MODEL_GPT: str = "gpt-4o-mini"
    OPENAI_MODEL_EMBED: str = "text-embedding-3-small"
    EMBED_DIM: int = 1536

    SQLITE_PATH: str = "./docdb.sqlite3"
    UPLOAD_DIR: str = "./uploads"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()

