"""
Help Topics read API.
"""

from typing import List
from fastapi import APIRouter, Depends

from app.core.auth import verify_api_key
from app.core.database import database
from app.schemas.topics import TopicResponse

router = APIRouter()


@router.get("/", response_model=List[TopicResponse])
async def list_topics(_api_key: str = Depends(verify_api_key)):
    """List all help topics."""
    rows = await database.fetch_all(
        """SELECT topic_id AS id, topic, dept_id, priority_id, sla_id,
                  CASE WHEN status_id = 0 THEN 1 ELSE 0 END AS isactive,
                  ispublic,
                  CASE WHEN noautoresp = 1 THEN 0 ELSE 1 END AS autoresp,
                  notes
           FROM ost_help_topic ORDER BY topic"""
    )
    return [dict(r) for r in rows]


@router.get("/{topic_id}", response_model=TopicResponse)
async def get_topic(topic_id: int, _api_key: str = Depends(verify_api_key)):
    """Get a single help topic."""
    row = await database.fetch_one(
        """SELECT topic_id AS id, topic, dept_id, priority_id, sla_id,
                  CASE WHEN status_id = 0 THEN 1 ELSE 0 END AS isactive,
                  ispublic,
                  CASE WHEN noautoresp = 1 THEN 0 ELSE 1 END AS autoresp,
                  notes
           FROM ost_help_topic WHERE topic_id = :tid""",
        {"tid": topic_id},
    )
    if not row:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Topic not found")
    return dict(row)