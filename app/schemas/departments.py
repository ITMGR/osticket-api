"""
Department schemas.
"""

from typing import Optional
from pydantic import BaseModel


class DepartmentResponse(BaseModel):
    id: int
    name: str
    signature: Optional[str] = None
    ispublic: bool = True
    manager_id: Optional[int] = None
    tpl_id: Optional[int] = None
    sla_id: Optional[int] = None
    autoresp_email_id: Optional[int] = None

    class Config:
        from_attributes = True