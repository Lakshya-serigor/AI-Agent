"""
Shared Thread Platform - Configuration Settings
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_name: str = Field(default="SharedThreadPlatform")
    debug: bool = Field(default=False)
    environment: str = Field(default="development")
    
    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/thread_platform"
    )
    database_echo: bool = Field(default=False)
    
    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0")
    
    # JWT Authentication
    jwt_secret_key: str = Field(default="your-super-secret-key-change-in-production")
    jwt_algorithm: str = Field(default="HS256")
    jwt_access_token_expire_minutes: int = Field(default=30)
    jwt_refresh_token_expire_days: int = Field(default=7)
    auth_enabled: bool = Field(default=False)  # Set to True in production
    
    # Aliases for auth module compatibility
    @property
    def SECRET_KEY(self) -> str:
        return self.jwt_secret_key
    
    @property
    def ALGORITHM(self) -> str:
        return self.jwt_algorithm
    
    @property
    def ACCESS_TOKEN_EXPIRE_MINUTES(self) -> int:
        return self.jwt_access_token_expire_minutes
    
    @property
    def REFRESH_TOKEN_EXPIRE_DAYS(self) -> int:
        return self.jwt_refresh_token_expire_days
    
    @property
    def AUTH_ENABLED(self) -> bool:
        return self.auth_enabled
    
    # OpenAI
    openai_api_key: str = Field(default="")
    
    # CORS
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"]
    )
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(default=60)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
