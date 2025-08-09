from functools import lru_cache
import os
from pydantic_settings import BaseSettings


@lru_cache()
class Settings(BaseSettings):
    client_id: str
    client_secret: str
    url_generation_token_waittime: str
    url_api_waittime: str
    expiration_duration: int

    class Config:
        env_file = "app/properties/" + os.getenv("env") + ".properties"

print(f"env_file: {Settings.Config.env_file}")

def get_settings():
    return Settings()