"""
SLA read API.
"""

from typing import List
from fastapi import APIRouter, Depends

from app.core.auth import verify_api_key
from app.core.database import database
from app.schemas.sla import SLAResponse

router = APIRouter()


@router.get("/", response_model=List[SLAResponse])
async def list_slas(_api_key: str = Depends(verify_api_key)):
    """List all SLAs."""
    rows = await database.fetch_all(
        """SELECT id, name, grace_period,
                  CASE WHEN flags & 1 = 1 THEN 1 ELSE 0 END AS isactive,
                  CASE WHEN flags & 2 = 2 THEN 1 ELSE 0 END AS transient,
                  notes
           FROM ost_sla ORDER BY name"""
    )
    return [dict(r) for r in rows]


@router.get("/{sla_id}", response_model=SLAResponse)
async def get_sla(sla_id: int, _api_key: str = Depends(verify_api_key)):
    """Get a single SLA."""
    row = await database.fetch_one(
        """SELECT id, name, grace_period,
                  CASE WHEN flags & 1 = 1 THEN 1 ELSE 0 END AS isactive,
                  CASE WHEN flags & 2 = 2 THEN 1 ELSE 0 END AS transient,
                  notes
           FROM ost_sla WHERE id = :sid""",
        {"sid": sla_id},
    )
    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="SLA not found")
    return dict(row)