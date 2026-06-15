"""
Organizations read API.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query

from app.core.auth import verify_api_key
from app.core.database import database
from app.schemas.common import PaginatedResponse, offset_limit
from app.schemas.organizations import OrganizationResponse

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[OrganizationResponse])
async def list_organizations(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    _api_key: str = Depends(verify_api_key),
):
    """List organizations."""
    count_row = await database.fetch_one("SELECT COUNT(*) AS cnt FROM ost_organization")
    total = count_row["cnt"]

    off, lim = offset_limit(page, page_size)
    rows = await database.fetch_all(
        """SELECT id, name, manager, status, domain
           FROM ost_organization ORDER BY name LIMIT :_lim OFFSET :_off""",
        {"_lim": lim, "_off": off},
    )
    items = [dict(r) for r in rows]
    return PaginatedResponse.create(items, total, page, page_size)


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(org_id: int, _api_key: str = Depends(verify_api_key)):
    """Get a single organization."""
    row = await database.fetch_one(
        "SELECT id, name, manager, status, domain FROM ost_organization WHERE id = :oid",
        {"oid": org_id},
    )
    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Organization not found")
    return dict(row)