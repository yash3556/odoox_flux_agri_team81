from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException, UploadFile
from pymongo.errors import PyMongoError
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.database import serialize_document
from app.modules.documents.schemas import DocumentReviewRequest, DocumentType

MAX_DOCUMENT_BYTES = 5 * 1024 * 1024
_IMAGE_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _detect_media(data: bytes) -> tuple[str, str] | None:
    if data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"):
        return "image/jpeg", ".jpg"
    if data.startswith(_IMAGE_PNG_SIGNATURE) and b"IEND\xaeB`\x82" in data[-16:]:
        return "image/png", ".png"
    if data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:]:
        return "application/pdf", ".pdf"
    return None


def _document_response(document: dict) -> dict:
    result = serialize_document(document)
    if result.get("farmer_id") is not None:
        result["farmer_id"] = str(result["farmer_id"])
    result.pop("storage_key", None)
    result.pop("uploaded_by", None)
    result.pop("reviewed_by", None)
    return result


async def upload_document(
    database: AsyncDatabase,
    farmer_id: str,
    document_type: DocumentType,
    upload: UploadFile,
    uploaded_by: str,
) -> dict:
    try:
        farmer_oid = ObjectId(farmer_id)
        actor_oid = ObjectId(uploaded_by)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_ID", "message": "Farmer or staff ID is invalid."},
        ) from None
    farmer = await database.farmers.find_one({"_id": farmer_oid}, {"_id": 1})
    if farmer is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "FARMER_NOT_FOUND", "message": "Farmer was not found."},
        )
    content = await upload.read(MAX_DOCUMENT_BYTES + 1)
    if not content:
        raise HTTPException(
            status_code=422,
            detail={"code": "EMPTY_DOCUMENT", "message": "The uploaded document is empty."},
        )
    if len(content) > MAX_DOCUMENT_BYTES:
        raise HTTPException(
            status_code=413,
            detail={"code": "DOCUMENT_TOO_LARGE", "message": "Documents must not exceed 5 MB."},
        )
    detected = _detect_media(content)
    if detected is None:
        raise HTTPException(
            status_code=415,
            detail={
                "code": "UNSUPPORTED_DOCUMENT_CONTENT",
                "message": "Only valid JPG, PNG, and PDF file signatures are accepted.",
            },
        )
    media_type, extension = detected
    storage_key = f"{uuid4().hex}{extension}"
    directory = Path(get_settings().upload_directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    file_path = directory / storage_key
    file_created = False
    try:
        with file_path.open("xb") as stored_file:
            file_created = True
            stored_file.write(content)
    except OSError:
        if file_created:
            file_path.unlink(missing_ok=True)
        raise
    document = {
        "farmer_id": farmer_oid,
        "document_type": document_type,
        "media_type": media_type,
        "size_bytes": len(content),
        "storage_key": storage_key,
        "status": "pending",
        "review_reason": None,
        "uploaded_by": actor_oid,
        "uploaded_at": datetime.now(timezone.utc),
        "reviewed_at": None,
        "reviewed_by": None,
    }
    try:
        result = await database.documents.insert_one(document)
    except PyMongoError:
        file_path.unlink(missing_ok=True)
        raise
    document["_id"] = result.inserted_id
    return _document_response(document)


async def list_documents(
    database: AsyncDatabase, farmer_id: str | None, page: int, page_size: int
) -> list[dict]:
    query: dict = {}
    if farmer_id is not None:
        try:
            query["farmer_id"] = ObjectId(farmer_id)
        except InvalidId:
            raise HTTPException(
                status_code=400,
                detail={"code": "INVALID_FARMER_ID", "message": "Farmer ID is invalid."},
            ) from None
    cursor = (
        database.documents.find(query)
        .sort("uploaded_at", -1)
        .skip((page - 1) * page_size)
        .limit(page_size)
    )
    documents = await cursor.to_list(length=page_size)
    return [_document_response(document) for document in documents]


async def review_document(
    database: AsyncDatabase,
    document_id: str,
    payload: DocumentReviewRequest,
    reviewed_by: str,
) -> dict:
    try:
        object_id = ObjectId(document_id)
        actor_oid = ObjectId(reviewed_by)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_DOCUMENT_ID", "message": "Document or staff ID is invalid."},
        ) from None
    document = await database.documents.find_one({"_id": object_id})
    if document is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "DOCUMENT_NOT_FOUND", "message": "Document was not found."},
        )
    if document["status"] != "pending":
        raise HTTPException(
            status_code=409,
            detail={"code": "DOCUMENT_ALREADY_REVIEWED", "message": "Only pending documents can be reviewed."},
        )
    reviewed_at = datetime.now(timezone.utc)
    result = await database.documents.update_one(
        {"_id": object_id, "status": "pending"},
        {
            "$set": {
                "status": payload.status,
                "review_reason": payload.reason,
                "reviewed_at": reviewed_at,
                "reviewed_by": actor_oid,
            }
        },
    )
    if result.modified_count != 1:
        raise HTTPException(
            status_code=409,
            detail={"code": "DOCUMENT_ALREADY_REVIEWED", "message": "Only pending documents can be reviewed."},
        )
    document.update(
        {
            "status": payload.status,
            "review_reason": payload.reason,
            "reviewed_at": reviewed_at,
            "reviewed_by": actor_oid,
        }
    )
    return _document_response(document)


async def get_document_file(database: AsyncDatabase, document_id: str) -> tuple[Path, str]:
    try:
        object_id = ObjectId(document_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_DOCUMENT_ID", "message": "Document ID is invalid."},
        ) from None
    document = await database.documents.find_one({"_id": object_id})
    if document is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "DOCUMENT_NOT_FOUND", "message": "Document was not found."},
        )
    storage_key = document["storage_key"]
    if Path(storage_key).name != storage_key:
        raise RuntimeError("Stored document key is invalid")
    file_path = Path(get_settings().upload_directory).resolve() / storage_key
    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail={"code": "DOCUMENT_FILE_NOT_FOUND", "message": "Stored document content is unavailable."},
        )
    return file_path, document["media_type"]
