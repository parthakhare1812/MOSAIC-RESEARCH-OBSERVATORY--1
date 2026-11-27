from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings loaded from environment variables or .env."""

    app_name: str = "MOSAIC"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False

    database_url: str = "postgresql+psycopg://mosaic:mosaic@localhost:5432/mosaic"
    database_echo: bool = False
    database_pool_size: int = Field(default=5, ge=1, le=30)
    database_max_overflow: int = Field(default=10, ge=0, le=50)

    clinicaltrials_base_url: str = "https://clinicaltrials.gov/api/v2"
    pubmed_base_url: str = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    ncbi_email: str = ""
    ncbi_api_key: str = ""
    ncbi_tool: str = "mosaic-clinical-trial-intelligence"

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dimension: int = Field(default=384, ge=1)
    confidence_review_threshold: float = Field(default=0.70, ge=0.0, le=1.0)
    overdue_results_days: int = Field(default=365, ge=1)

    llm_provider: str = "none"
    llm_api_key: str = ""
    llm_model: str = ""

    log_level: str = "INFO"
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
