from pathlib import Path
from typing import Literal
from urllib.parse import quote

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"), extra="ignore", hide_input_in_errors=True
    )
    database_url: str = ""
    postgres_host: str = "localhost"
    postgres_user: str = "medai"
    postgres_password: str = ""
    postgres_db: str = "medai"
    jwt_secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = Field(15, ge=1)
    refresh_token_expire_days: int = Field(7, ge=1)
    cookie_secure: bool = False
    llm_provider: Literal["gemini", "openai", "ollama"] = "gemini"
    llm_model: str = ""
    google_api_key: str = ""
    gemini_live_chat: bool = False
    study_envelope: str = Field(default="", repr=False)
    study_server_key: str = Field(default="", repr=False)
    study_daily_budget: int = Field(default=100, ge=0)
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    gemini_model: str = "gemini-flash-latest"
    ollama_base_url: str = ""
    ollama_model: str = "gemma3:4b"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    onnx_dir: Path | None = None
    store_pdfs_in_db: bool = False
    static_dir: Path | None = None
    embedding_dimension: int = Field(384, ge=1, le=2000)
    rag_top_k: int = Field(4, ge=1, le=12)
    min_similarity: float = Field(0.38, ge=0, le=1)
    chunk_size: int = Field(800, ge=16, le=2000)
    chunk_overlap: int = Field(150, ge=0)
    max_upload_size_mb: int = Field(20, ge=1, le=100)
    cors_origins: str = "http://localhost:5173,http://localhost:8080,http://127.0.0.1:5173,http://127.0.0.1:8080"
    upload_dir: Path = Path("uploads")
    cpu_threads: int = Field(4, ge=1, le=32)
    batch_size: int = Field(16, ge=1, le=128)
    request_timeout: int = Field(90, ge=10, le=300)
    rate_limit: int = Field(100, ge=1)

    @model_validator(mode="after")
    def check(self):
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("Overlap must be smaller than chunk size")
        if (
            self.onnx_dir
            and self.embedding_model != "sentence-transformers/all-MiniLM-L6-v2"
        ):
            raise ValueError("The compact runtime requires all-MiniLM-L6-v2")
        if not self.database_url:
            if not self.postgres_password:
                raise ValueError("Configure POSTGRES_PASSWORD or DATABASE_URL")
            self.database_url = f"postgresql+asyncpg://{self.postgres_user}:{quote(self.postgres_password, safe='')}@{self.postgres_host}/{self.postgres_db}"
        if "*" in self.cors_origins:
            raise ValueError("Specify exact origins")
        return self

    @property
    def providers(self):
        models = {
            "gemini": self.gemini_model,
            "openai": self.openai_model,
            "ollama": self.ollama_model,
        }
        if self.llm_model:
            models[self.llm_provider] = self.llm_model
        enabled = {
            "gemini": self.google_api_key if self.gemini_live_chat else "",
            "openai": self.openai_api_key,
            "ollama": self.ollama_base_url,
        }
        return {key: value for key, value in models.items() if enabled[key]}


settings = Settings()
