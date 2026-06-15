"""
Ticket schemas — request/response models.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# ── Ticket ──

class TicketBase(BaseModel):
    number: Optional[str] = None
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    user_name: Optional[str] = None
    staff_id: Optional[int] = None
    team_id: Optional[int] = None
    dept_id: Optional[int] = None
    topic_id: Optional[int] = None
    sla_id: Optional[int] = None
    status_id: Optional[int] = None
    source: Optional[str] = None
    subject: Optional[str] = None


class TicketCreate(BaseModel):
    """Payload for creating a new ticket via the proxy."""
    name: str
    email: str
    subject: str
    message: str
    topic_id: Optional[int] = None
    dept_id: Optional[int] = None
    priority_id: Optional[int] = None
    sla_id: Optional[int] = None
    source: str = "API"
    alert: bool = True
    autorespond: bool = True
    ip: Optional[str] = None


class TicketUpdate(BaseModel):
    """Partial update of a ticket."""
    subject: Optional[str] = None
    status_id: Optional[int] = None
    staff_id: Optional[int] = None
    team_id: Optional[int] = None
    sla_id: Optional[int] = None
    dept_id: Optional[int] = None
    topic_id: Optional[int] = None
    due_date: Optional[str] = None


class TicketResponse(TicketBase):
    ticket_id: int
    number: str
    created: datetime
    updated: datetime
    closed: Optional[datetime] = None
    duedate: Optional[datetime] = None
    isoverdue: bool = False
    isanswered: bool = False

    class Config:
        from_attributes = True


# ── Thread Entry ──

class ThreadEntryBase(BaseModel):
    thread_id: int
    staff_id: Optional[int] = None
    user_id: Optional[int] = None
    type: str  # M=message, R=response, N=note
    body: str
    format: str = "html"
    ip_address: Optional[str] = None
    created: Optional[datetime] = None


class ThreadEntryCreate(BaseModel):
    """Add a reply or internal note to a ticket."""
    type: str = Field(pattern=r"^[MRN]$", description="M=message, R=response, N=note")
    body: str
    format: str = "html"
    staff_id: Optional[int] = None
    poster: Optional[str] = None
    ip_address: Optional[str] = None
    title: Optional[str] = None


class ThreadEntryResponse(ThreadEntryBase):
    id: int
    poster: Optional[str] = None
    title: Optional[str] = None

    class Config:
        from_attributes = True


# ── Ticket Status ──

class TicketStatusResponse(BaseModel):
    id: int
    name: str
    state: str  # open, closed, archived, deleted
    mode: int = 0

    class Config:
        from_attributes = True


# ── Ticket Detail (with thread) ──

class TicketDetailResponse(TicketResponse):
    thread_entries: List[ThreadEntryResponse] = []