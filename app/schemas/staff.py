"""
Staff (agent) schemas.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class StaffResponse(BaseModel):
    id: int
    email: str
    firstname: Optional[str] = None
    lastname: Optional[str] = None
    username: Optional[str] = None
    isactive: bool = True
    isadmin: bool = False
    isvisible: bool = True
    dept_id: Optional[int] = None
    role_id: Optional[int] = None
    created: Optional[datetime] = None
    lastlogin: Optional[datetime] = None

    class Config:
        from_attributes = True


class StaffCreate(BaseModel):
    email: str
    firstname: str
    lastname: str
    username: str
    password: str
    dept_id: Optional[int] = None
    role_id: Optional[int] = None
    isadmin: bool = False
    isactive: bool = True
    isvisible: bool = True