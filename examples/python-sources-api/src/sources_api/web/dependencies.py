import secrets
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sources_api.data import Store
from sources_api.problems import UnauthorizedError
from sources_api.settings import Settings, get_settings

type SettingsDep = Annotated[Settings, Depends(get_settings)]


@lru_cache
def get_store() -> Store:
    # The only place a Store is created; lifespan closes it (R7).
    return Store(get_settings().database_url)


type StoreDep = Annotated[Store, Depends(get_store)]

_bearer = HTTPBearer(auto_error=False)


def require_admin(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: SettingsDep,
) -> None:
    token = credentials.credentials if credentials else ""
    expected = settings.admin_api_token.get_secret_value()
    # Bytes, because compare_digest raises TypeError on a non-ASCII str.
    if not secrets.compare_digest(token.encode(), expected.encode()):
        raise UnauthorizedError
