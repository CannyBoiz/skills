from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Otherwise a validation error prints every input, DATABASE_URL's password too.
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    database_url: str
    admin_api_token: SecretStr


@lru_cache
def get_settings() -> Settings:
    # The one place that reads the environment (R7).
    return Settings.model_validate({})
