from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database, serialize_document
from app.core.permissions import CurrentUser, require_roles


class AuditLogResponse(BaseModel):
    id: str
    action: str
    entity_type: str
    entity_id: str | None = None
    actor_id: str | None = None
    actor_name: str | None = None
    actor_role: str | None = None
    summary: str
    details: dict[str, Any] | None = None
    created_at: datetime


async def log_audit(
    database: AsyncDatabase,
    action: str,
    entity_type: str,
    summary: str,
    entity_id: str | None = None,
    actor: CurrentUser | None = None,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    document = {
        "action": action,
        "entity_type": entity_type,
        "entity_id": str(entity_id) if entity_id is not None else None,
        "actor_id": actor.id if actor else None,
        "actor_name": actor.name if actor else "System",
        "actor_role": actor.role if actor else "system",
        "summary": summary,
        "details": details or {},
        "created_at": datetime.now(timezone.utc),
    }
    result = await database.audit_logs.insert_one(document)
    document["_id"] = result.inserted_id
    return serialize_document(document)


router = APIRouter(prefix="/audit-logs", tags=["audit"])
AuditViewer = Annotated[CurrentUser, Depends(require_roles("admin", "owner"))]


@router.get("", response_model=list[AuditLogResponse])
async def get_audit_logs(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: AuditViewer,
    entity_type: str | None = Query(default=None),
    entity_id: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
) -> list[AuditLogResponse]:
    query: dict[str, Any] = {}
    if entity_type:
        query["entity_type"] = entity_type
    if entity_id:
        query["entity_id"] = entity_id
    docs = (
        await database.audit_logs.find(query)
        .sort("created_at", -1)
        .skip((page - 1) * page_size)
        .limit(page_size)
        .to_list(length=page_size)
    )
    return [serialize_document(doc) for doc in docs]
