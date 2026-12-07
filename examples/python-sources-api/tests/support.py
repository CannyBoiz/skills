from collections.abc import Callable
from unittest.mock import create_autospec

from sources_api.data import Store
from sources_api.main import app
from sources_api.web.dependencies import get_store

ADMIN = {"Authorization": "Bearer admin-token"}


def strict_fake[T](spec: type[T], **overrides: Callable[..., object]) -> T:
    """A fake whose public methods all raise unless the test overrides them (R17).

    create_autospec also rejects unknown attributes and calls with the wrong arguments,
    so a route that calls something the test didn't expect fails loudly.
    """
    fake = create_autospec(spec, spec_set=True, instance=True)
    for name in dir(spec):
        if name.startswith("_") or not callable(getattr(spec, name)):
            continue
        unexpected = AssertionError(f"{spec.__name__}.{name} was not expected")
        getattr(fake, name).side_effect = overrides.pop(name, unexpected)
    if overrides:
        raise TypeError(f"{spec.__name__} has no methods {sorted(overrides)}")
    return fake


def use_store(store: Store) -> None:
    app.dependency_overrides[get_store] = lambda: store
