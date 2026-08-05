"""
AI agent schemas.
"""

from typing import Optional, List
from pydantic import BaseModel, Field


class AIAgentTicketRequest(BaseModel):
    """Run AI agent over a ticket and optionally append the generated reply."""
    ticket_id: int
    execute: bool = True
    instruction: Optional[str] = Field(
        default=None,
        description="Optional extra instruction for the model.",
    )
    prompt_group_ids: List[int] = Field(
        default_factory=list,
        description="Active prompt groups to run sequentially before producing the final reply.",
    )
    final_prompt_id: Optional[int] = Field(
        default=None,
        description=(
            "Prompt output to use as the final ticket reply. "
            "Defaults to the last executed prompt when omitted."
        ),
    )
    staff_id: Optional[int] = None
    poster: Optional[str] = "AI-Agent"
    ip_address: Optional[str] = None
    title: Optional[str] = None


class AIAgentStepResponse(BaseModel):
    group_id: Optional[int] = None
    group_name: Optional[str] = None
    prompt_id: Optional[int] = None
    prompt_name: str
    role: str
    output: str


class AIAgentTicketResponse(BaseModel):
    ticket_id: int
    model: str
    executed: bool
    body: str
    threads_read: int
    steps: List[AIAgentStepResponse] = Field(default_factory=list)
    entry_id: Optional[int] = None
    latest_thread_entry_id: Optional[int] = None
