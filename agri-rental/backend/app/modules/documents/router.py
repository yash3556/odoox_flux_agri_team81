from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import FileResponse
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.documents.schemas import (
    DocumentResponse,
    DocumentReviewRequest,
    DocumentType,
)
from app.modules.documents.service import (
    get_document_file,
    list_documents,
    review_document,
    upload_document,
)

router = APIRouter(prefix="/documents", tags=["documents"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]


@router.post("/farmers/{farmer_id}", response_model=DocumentResponse, status_code=201)
async def add_document(
    farmer_id: str,
    user: StaffUser,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    document_type: DocumentType = Form(...),
    file: UploadFile = File(...),
) -> DocumentResponse:
    return await upload_document(database, farmer_id, document_type, file, user.id)


@router.get("", response_model=list[DocumentResponse])
async def get_documents(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    farmer_id: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
) -> list[DocumentResponse]:
    return await list_documents(database, farmer_id, page, page_size)


@router.patch("/{document_id}/review", response_model=DocumentResponse)
async def review_document_route(
    payload: DocumentReviewRequest,
    user: StaffUser,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    document_id: str,
) -> DocumentResponse:
    return await review_document(database, document_id, payload, user.id)


@router.get("/{document_id}/content")
async def read_document_content(
    document_id: str,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> FileResponse:
    file_path, media_type = await get_document_file(database, document_id)
    return FileResponse(
        file_path,
        media_type=media_type,
        filename=file_path.name,
        content_disposition_type="attachment",
        headers={"X-Content-Type-Options": "nosniff"},
    )
