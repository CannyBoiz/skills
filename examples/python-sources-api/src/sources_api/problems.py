from typing import ClassVar


class ProblemError(Exception):
    """An expected failure, answered as Problem Details with its code (R8, R9)."""

    code: ClassVar[str]
    status: ClassVar[int]
    detail: ClassVar[str]

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        # A subclass missing one fails at import, not on the request that raises it.
        missing = [
            name for name in ("code", "status", "detail") if not hasattr(cls, name)
        ]
        if missing:
            raise TypeError(f"{cls.__name__} must define {', '.join(missing)}")

    def __init__(self, **extensions: object) -> None:
        super().__init__(self.detail)
        self.extensions = extensions


class UnauthorizedError(ProblemError):
    code = "unauthorized"
    status = 401
    detail = "A valid admin token is required."
