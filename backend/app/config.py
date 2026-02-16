from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "postgresql://user:password@db:5432/course_db"
    REDIS_URL: str = "redis://redis:6379/0"
    API_TITLE: str = "NYU Course Navigator API"
    DEBUG: bool = True

    # Scraper settings
    DEFAULT_SCRAPE_URL: str = "https://bulletins.nyu.edu/courses/"

    # Auth settings
    SECRET_KEY: str = "SUPER_SECRET_KEY_REPLACE_ME"  # In production, use a secure key
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 1 week
    OTP_EXPIRE_MINUTES: int = 10

    # Email settings (for OTP) - Defaults to console logging if not configured
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    EMAILS_FROM: str = "no-reply@nyu-course-search.com"

    # Hybrid Cloud/Edge Settings
    LLM_PROVIDER: str = "hybrid"
    GROQ_API_KEY: str | None = None
    OPENROUTER_API_KEY: str | None = None

    # Graph DB Settings
    NEO4J_URI: str = "bolt://neo4j:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    # Cloud-Native API Keys (SOTA Free Tiers)
    HF_INFERENCE_API_KEY: str | None = None  # For BGE-M3 Embeddings
    JINA_API_KEY: str | None = None  # For Reranking

    # Ingestion
    UPLOAD_DIR: str = "/app/uploads"


settings = Settings()
