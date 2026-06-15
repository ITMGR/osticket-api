"""
Departments read API.
"""

from typing import List
from fastapi import APIRouter, Depends, Query

from app.core.auth import verify_api_key
from app.core.database import database
from app.schemas.departments import DepartmentResponse

router = APIRouter()


@router.get("/", response_model=List[DepartmentResponse])
async def list_departments(_api_key: str = Depends(verify_api_key)):
    """List all departments."""
    rows = await database.fetch_all(
        """SELECT id, name, signature, ispublic, manager_id, tpl_id, sla_id,
                  autoresp_email_id
           FROM ost_department ORDER BY name"""
    )
    return [dict(r) for r in rows]


@router.get("/{dept_id}", response_model=DepartmentResponse)
async def get_department(dept_id: int, _api_key: str = Depends(verify_api_key)):
    """Get a single department."""
    row = await database.fetch_one(
        """SELECT id, name, signature, ispublic, manager_id, tpl_id, sla_id,
                  autoresp_email_id
           FROM ost_department WHERE id = :did""",
        {"did": dept_id},
    )
    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Department not found")
    return dict(row)