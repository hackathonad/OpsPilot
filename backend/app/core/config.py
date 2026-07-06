import os
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    PROJECT_NAME: str = "OpsPilot AI Backend"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    
    # Database Settings
    # Default to sqlite in-memory or fallback URL for local run if postgres not running
    DATABASE_URL: str = "sqlite:///./opspilot.db"
    
    # Security / Auth Placeholders
    JWT_SECRET_KEY: str = "placeholder_jwt_secret_key_for_ops_pilot_ai"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    
    # LLM Provider Settings
    LLM_PROVIDER: str = "groq"              # "groq" or "openrouter"
    LLM_MODEL: str = "llama-3.1-8b-instant" # default Groq model
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 1024
    LLM_TIMEOUT_SECONDS: int = 30
    AGENT_MAX_RETRIES: int = 3

    # Integration Key Placeholders
    OPENROUTER_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    GMAIL_CLIENT_ID: Optional[str] = None
    GMAIL_CLIENT_SECRET: Optional[str] = None
    RESEND_API_KEY: Optional[str] = None
    REDIS_URL: Optional[str] = None

    model_config = SettingsConfigDict(
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
