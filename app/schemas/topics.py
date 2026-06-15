"""
Help Topic schemas.
"""

from typing import Optional
from pydantic import BaseModel


class TopicResponse(BaseModel):
    id: int
    topic: str
    dept_id: Optional[int] = None
    priority_id: Optional[int] = None
    sla_id: Optional[int] = None
    isactive: bool = True
    ispublic: bool = True
    autoresp: bool = True
    note: Optional[str] = None

    class Config:
        from_attributes = True