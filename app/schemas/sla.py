"""
SLA schemas.
"""

from typing import Optional
from pydantic import BaseModel


class SLAResponse(BaseModel):
    id: int
    name: str
    grace_period: int  # in hours
    isactive: bool = True
    transient: bool = False
    notes: Optional[str] = None

    class Config:
        from_attributes = True