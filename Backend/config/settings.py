from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, StringConstraints
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-4-hydrogen"
    llm_temperature: float = 0.1
    embedding_provider: str = "local"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chroma_persist_dir: str = "./chroma_db"
    chroma_collection: str = "campusrag_chunks"
    top_k: int = 5
    min_relevance_score: float | None = None
    chunk_size: int = 800
    chunk_overlap: int = 120
    database_url: SecretStr | None = None
    test_database_url: SecretStr | None = None
    max_upload_mb: int = Field(default=25, gt=0)
    cors_origins: Annotated[str, StringConstraints(strip_whitespace=True)] = (
        "http://localhost:5173"
    )
    admin_api_key: SecretStr | None = None
    scraper_user_agent: str = "CampusRAG-Student-Project"
    scraper_delay_seconds: float = 2
    app_version: str = "0.1.0"
    use_mock_rag: bool = True

    @property
    def allowed_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


settings = Settings()
