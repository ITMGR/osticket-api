"""
Staff (agents) read API.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query

from app.core.auth import verify_api_key
from app.core.database import database
from app.schemas.common import PaginatedResponse, offset_limit
from app.schemas.staff import StaffResponse

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[StaffResponse])
async def list_staff(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    isactive: Optional[bool] = None,
    _api_key: str = Depends(verify_api_key),
):
    """List staff members."""
    conditions = []
    params = {}

    if isactive is not None:
        conditions.append("s.isactive = :active")
        params["active"] = int(isactive)

    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    count_row = await database.fetch_one(
        f"SELECT COUNT(*) AS cnt FROM ost_staff s {where}", params
    )
    total = count_row["cnt"]

    off, lim = offset_limit(page, page_size)
    params["_off"] = off
    params["_lim"] = lim
    rows = await database.fetch_all(
        """SELECT s.staff_id AS id, s.email, s.firstname, s.lastname, s.username,
                  s.isactive, s.isadmin, s.isvisible, s.dept_id, s.role_id,
                  s.created, s.lastlogin
           FROM ost_staff s {where} ORDER BY s.lastname, s.firstname
           LIMIT :_lim OFFSET :_off""".format(where=where),
        params,
    )

    items = [dict(r) for r in rows]
    return PaginatedResponse.create(items, total, page, page_size)


@router.get("/{staff_id}", response_model=StaffResponse)
async def get_staff(staff_id: int, _api_key: str = Depends(verify_api_key)):
    """Get a single staff member."""
    row = await database.fetch_one(
        """SELECT staff_id AS id, email, firstname, lastname, username, isactive, isadmin,
                  isvisible, dept_id, role_id, created, lastlogin
           FROM ost_staff WHERE staff_id = :sid""",
        {"sid": staff_id},
    )
    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Staff not found")
    return dict(row)