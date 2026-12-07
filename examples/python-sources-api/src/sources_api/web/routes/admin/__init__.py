from fastapi import APIRouter, Depends

from sources_api.web.dependencies import require_admin
from sources_api.web.routes.admin import sources

router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
router.include_router(sources.router)
