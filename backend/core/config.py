# backend/core/config.py
import logging
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import SecretStr
from typing import Optional

# Setup production logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

class Settings(BaseSettings):
    # LLM Keys
    OPENAI_API_KEY: Optional[SecretStr] = None
    GROQ_API_KEY: Optional[SecretStr] = None
    LLM_PROVIDER: str = "openai" # Defaults to openai, can be 'groq'
    
    # Tool Keys
    TAVILY_API_KEY: SecretStr
    
    # LangSmith (Optional)
    LANGCHAIN_TRACING_V2: str = "false"
    LANGCHAIN_API_KEY: Optional[SecretStr] = None
    LANGCHAIN_PROJECT: str = "ResearchMind"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

# Instantiate settings to be imported by other modules
settings = Settings()