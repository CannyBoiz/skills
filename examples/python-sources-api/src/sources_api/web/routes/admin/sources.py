from fastapi import APIRouter, Response

from sources_api.contracts.sources import (
    CreateSourceRequest,
    SourceListResponse,
    SourceResponse,
)
from sources_api.web.dependencies import StoreDep

router = APIRouter(prefix="/sources")


@router.post("", status_code=201)
async def create_source(
    body: CreateSourceRequest, store: StoreDep, response: Response
) -> SourceResponse:
    source = await store.create_source(body)
    response.headers["Location"] = f"/api/admin/sources/{source.id}"
    return source


@router.get("")
async def list_sources(store: StoreDep) -> SourceListResponse:
    return await store.list_sources()
