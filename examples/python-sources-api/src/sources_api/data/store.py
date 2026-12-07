from psycopg.errors import UniqueViolation
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from sources_api.contracts.sources import (
    CreateSourceRequest,
    SourceListResponse,
    SourceResponse,
)
from sources_api.data.errors import SourceUrlConflictError
from sources_api.data.tables import SourceRow


class Store:
    """The app's only way to the database; the engine never leaves this package (R5)."""

    def __init__(self, database_url: str) -> None:
        self._engine = create_async_engine(database_url, pool_pre_ping=True)
        self._sessions = async_sessionmaker(self._engine, expire_on_commit=False)

    async def create_source(self, request: CreateSourceRequest) -> SourceResponse:
        row = SourceRow(url=str(request.url), published_at=request.published_at)
        try:
            async with self._sessions.begin() as session:
                session.add(row)
        except IntegrityError as error:
            # The constraint decides, so concurrent duplicates can't both succeed.
            if isinstance(error.orig, UniqueViolation):
                raise SourceUrlConflictError from error
            raise
        return SourceResponse.model_validate(row, from_attributes=True)

    async def list_sources(self) -> SourceListResponse:
        async with self._sessions() as session:
            rows = await session.scalars(select(SourceRow).order_by(SourceRow.id))
            items = [
                SourceResponse.model_validate(row, from_attributes=True) for row in rows
            ]
        return SourceListResponse(items=items)

    async def check_readiness(self) -> None:
        async with self._engine.connect() as connection:
            await connection.execute(text("select 1"))

    async def close(self) -> None:
        await self._engine.dispose()
