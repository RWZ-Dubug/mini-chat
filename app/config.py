from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'postgresql+psycopg://minichat:invalid@127.0.0.1:55432/minichat'
    redis_url: str = 'redis://127.0.0.1:56379/0'
    llm_api_key: str = ''
    llm_base_url: str = 'https://api.openai.com/v1'
    llm_model: str = ''
    system_prompt: str = '你是一位耐心、准确的中文助手。'
    cache_ttl: int = 60

settings = Settings()
