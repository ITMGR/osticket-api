"""
PromptGroup / Prompt management endpoints.
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import verify_api_key
from app.core.database import database
from app.schemas.prompts import (
    PromptCreate,
    PromptGroupCreate,
    PromptGroupResponse,
    PromptGroupUpdate,
    PromptResponse,
    PromptUpdate,
)

router = APIRouter()


async def ensure_prompt_tables() -> None:
    await database.execute(
        """CREATE TABLE IF NOT EXISTS ost_api_prompt_groups (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(190) NOT NULL UNIQUE,
            description TEXT NULL,
            is_active TINYINT(1) NOT NULL DEFAULT 1,
            created DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"""
    )
    await database.execute(
        """CREATE TABLE IF NOT EXISTS ost_api_prompts (
            id INT AUTO_INCREMENT PRIMARY KEY,
            group_id INT NOT NULL,
            name VARCHAR(190) NOT NULL,
            role VARCHAR(32) NOT NULL DEFAULT 'system',
            content MEDIUMTEXT NOT NULL,
            sort_order INT NOT NULL DEFAULT 0,
            is_active TINYINT(1) NOT NULL DEFAULT 1,
            created DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_prompt_group_sort (group_id, sort_order, id),
            CONSTRAINT fk_ost_api_prompts_group
                FOREIGN KEY (group_id) REFERENCES ost_api_prompt_groups(id)
                ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"""
    )


def _row_to_prompt(row) -> dict:
    data = dict(row)
    return {
        "id": data["id"],
        "group_id": data["group_id"],
        "name": data["name"],
        "role": data["role"],
        "content": data["content"],
        "sort_order": data["sort_order"],
        "is_active": bool(data["is_active"]),
        "created": data["created"],
        "updated": data["updated"],
    }


def _row_to_group(row, prompts: list[dict] | None = None) -> dict:
    data = dict(row)
    return {
        "id": data["id"],
        "name": data["name"],
        "description": data["description"],
        "is_active": bool(data["is_active"]),
        "created": data["created"],
        "updated": data["updated"],
        "prompts": prompts or [],
    }


async def _get_group_or_404(group_id: int):
    row = await database.fetch_one(
        "SELECT * FROM ost_api_prompt_groups WHERE id = :id",
        {"id": group_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Prompt group not found")
    return row


async def _get_prompt_or_404(prompt_id: int):
    row = await database.fetch_one(
        "SELECT * FROM ost_api_prompts WHERE id = :id",
        {"id": prompt_id},
    )
    if not row:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return row


async def _fetch_prompts_for_group(group_id: int) -> list[dict]:
    rows = await database.fetch_all(
        """SELECT * FROM ost_api_prompts
           WHERE group_id = :group_id
           ORDER BY sort_order ASC, id ASC""",
        {"group_id": group_id},
    )
    return [_row_to_prompt(row) for row in rows]


@router.get("/prompt-groups", response_model=List[PromptGroupResponse])
async def list_prompt_groups(_api_key: str = Depends(verify_api_key)):
    await ensure_prompt_tables()
    groups = await database.fetch_all(
        "SELECT * FROM ost_api_prompt_groups ORDER BY name ASC"
    )
    result = []
    for group in groups:
        prompts = await _fetch_prompts_for_group(group["id"])
        result.append(_row_to_group(group, prompts))
    return result


@router.post(
    "/prompt-groups",
    response_model=PromptGroupResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_prompt_group(
    payload: PromptGroupCreate,
    _api_key: str = Depends(verify_api_key),
):
    await ensure_prompt_tables()
    try:
        group_id = await database.execute(
            """INSERT INTO ost_api_prompt_groups (name, description, is_active)
               VALUES (:name, :description, :is_active)""",
            {
                "name": payload.name,
                "description": payload.description,
                "is_active": int(payload.is_active),
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=409, detail="Prompt group already exists") from exc

    for prompt in payload.prompts:
        await database.execute(
            """INSERT INTO ost_api_prompts
               (group_id, name, role, content, sort_order, is_active)
               VALUES (:group_id, :name, :role, :content, :sort_order, :is_active)""",
            {
                "group_id": group_id,
                "name": prompt.name,
                "role": prompt.role,
                "content": prompt.content,
                "sort_order": prompt.sort_order,
                "is_active": int(prompt.is_active),
            },
        )

    group = await _get_group_or_404(group_id)
    return _row_to_group(group, await _fetch_prompts_for_group(group_id))


@router.get("/prompt-groups/{group_id}", response_model=PromptGroupResponse)
async def get_prompt_group(
    group_id: int,
    _api_key: str = Depends(verify_api_key),
):
    await ensure_prompt_tables()
    group = await _get_group_or_404(group_id)
    return _row_to_group(group, await _fetch_prompts_for_group(group_id))


@router.patch("/prompt-groups/{group_id}", response_model=PromptGroupResponse)
async def update_prompt_group(
    group_id: int,
    payload: PromptGroupUpdate,
    _api_key: str = Depends(verify_api_key),
):
    await ensure_prompt_tables()
    await _get_group_or_404(group_id)

    fields = []
    params = {"id": group_id}
    if payload.name is not None:
        fields.append("name = :name")
        params["name"] = payload.name
    if payload.description is not None:
        fields.append("description = :description")
        params["description"] = payload.description
    if payload.is_active is not None:
        fields.append("is_active = :is_active")
        params["is_active"] = int(payload.is_active)

    if fields:
        await database.execute(
            f"UPDATE ost_api_prompt_groups SET {', '.join(fields)} WHERE id = :id",
            params,
        )

    group = await _get_group_or_404(group_id)
    return _row_to_group(group, await _fetch_prompts_for_group(group_id))


@router.delete("/prompt-groups/{group_id}")
async def delete_prompt_group(
    group_id: int,
    _api_key: str = Depends(verify_api_key),
):
    await ensure_prompt_tables()
    await _get_group_or_404(group_id)
    await database.execute(
        "DELETE FROM ost_api_prompt_groups WHERE id = :id",
        {"id": group_id},
    )
    return {"message": "Prompt group deleted"}


@router.post(
    "/prompt-groups/{group_id}/prompts",
    response_model=PromptResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_prompt(
    group_id: int,
    payload: PromptCreate,
    _api_key: str = Depends(verify_api_key),
):
    await ensure_prompt_tables()
    await _get_group_or_404(group_id)
    prompt_id = await database.execute(
        """INSERT INTO ost_api_prompts
           (group_id, name, role, content, sort_order, is_active)
           VALUES (:group_id, :name, :role, :content, :sort_order, :is_active)""",
        {
            "group_id": group_id,
            "name": payload.name,
            "role": payload.role,
            "content": payload.content,
            "sort_order": payload.sort_order,
            "is_active": int(payload.is_active),
        },
    )
    return _row_to_prompt(await _get_prompt_or_404(prompt_id))


@router.patch("/prompts/{prompt_id}", response_model=PromptResponse)
async def update_prompt(
    prompt_id: int,
    payload: PromptUpdate,
    _api_key: str = Depends(verify_api_key),
):
    await ensure_prompt_tables()
    await _get_prompt_or_404(prompt_id)

    fields = []
    params = {"id": prompt_id}
    for name in ("name", "role", "content", "sort_order"):
        value = getattr(payload, name)
        if value is not None:
            fields.append(f"{name} = :{name}")
            params[name] = value
    if payload.is_active is not None:
        fields.append("is_active = :is_active")
        params["is_active"] = int(payload.is_active)

    if fields:
        await database.execute(
            f"UPDATE ost_api_prompts SET {', '.join(fields)} WHERE id = :id",
            params,
        )

    return _row_to_prompt(await _get_prompt_or_404(prompt_id))


@router.delete("/prompts/{prompt_id}")
async def delete_prompt(
    prompt_id: int,
    _api_key: str = Depends(verify_api_key),
):
    await ensure_prompt_tables()
    await _get_prompt_or_404(prompt_id)
    await database.execute(
        "DELETE FROM ost_api_prompts WHERE id = :id",
        {"id": prompt_id},
    )
    return {"message": "Prompt deleted"}
