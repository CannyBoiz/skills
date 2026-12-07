from pydantic import AwareDatetime, BaseModel, ConfigDict, HttpUrl, PositiveInt

from sources_api.contracts.common import IsoDatetime


class CreateSourceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    url: HttpUrl
    published_at: IsoDatetime | None


class SourceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: PositiveInt
    url: str
    published_at: AwareDatetime | None


class SourceListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    items: list[SourceResponse]
