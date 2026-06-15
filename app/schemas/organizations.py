"""
Organization schemas.
"""

from typing import Optional
from pydantic import BaseModel


class OrganizationResponse(BaseModel):
    id: int
    name: str
    manager: Optional[str] = None
    status: int = 0
    domain: Optional[str] = None

    class Config:
        from_attributes = True