from typing import Annotated

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field
from pydantic_core import PydanticCustomError


def _require_string(value: object) -> object:
    # Lax mode would also accept a Unix timestamp; the contract allows
    # ISO 8601 strings only.
    if not isinstance(value, str):
        # Not ValueError, whose message Pydantic prefixes with "Value error, ".
        raise PydanticCustomError(
            "iso_datetime_type", "Input should be an ISO 8601 string"
        )
    return value


type IsoDatetime = Annotated[AwareDatetime, BeforeValidator(_require_string)]


class FieldError(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    path: str
    message: str


class ProblemDetails(BaseModel):
    """Every error body (R11), documented in openapi.json for generated clients."""

    # RFC 9457 allows extension members, so this one contract allows extra fields.
    model_config = ConfigDict(extra="allow", frozen=True)

    type: str
    title: str
    status: int
    code: str
    detail: str
    # Problem Details keeps requestId's casing on every stack (ADR 0004).
    request_id: str = Field(alias="requestId")
    errors: list[FieldError] | None = None
