"""
Prompt group and prompt schemas.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class PromptBase(BaseModel):
    name: str
    role: str = Field(default="system", pattern=r"^(system|developer|user|assistant)$")
    content: str
    sort_order: int = 0
    is_active: bool = True


class PromptCreate(PromptBase):
    pass


class PromptUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = Field(default=None, pattern=r"^(system|developer|user|assistant)$")
    content: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[bool] = None


class PromptResponse(PromptBase):
    id: int
    group_id: int
    created: datetime
    updated: datetime


class PromptGroupBase(BaseModel):
    name: str
    description: Optional[str] = None
    is_active: bool = True


class PromptGroupCreate(PromptGroupBase):
    prompts: List[PromptCreate] = Field(default_factory=list)


class PromptGroupUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class PromptGroupResponse(PromptGroupBase):
    id: int
    created: datetime
    updated: datetime
    prompts: List[PromptResponse] = Field(default_factory=list)
