import asyncio
from io import BytesIO

import pytest
from bson import ObjectId
from fastapi import HTTPException
from starlette.datastructures import UploadFile

import app.modules.documents.service as document_service
from app.core.config import Settings
from app.modules.documents.schemas import DocumentReviewRequest
from app.modules.documents.service import (
    MAX_DOCUMENT_BYTES,
    get_document_file,
    review_document,
    upload_document,
)


class FarmerCollection:
    def __init__(self, farmer_id: ObjectId) -> None:
        self.farmer_id = farmer_id

    async def find_one(self, query: dict, projection: dict | None = None) -> dict | None:
        return {"_id": self.farmer_id} if query.get("_id") == self.farmer_id else None


class DocumentCollection:
    def __init__(self) -> None:
        self.documents: list[dict] = []

    async def insert_one(self, document: dict):
        stored = {**document, "_id": ObjectId()}
        self.documents.append(stored)
        return type("InsertResult", (), {"inserted_id": stored["_id"]})()

    async def find_one(self, query: dict) -> dict | None:
        return next(
            (
                document
                for document in self.documents
                if all(document.get(key) == value for key, value in query.items())
            ),
            None,
        )

    async def update_one(self, query: dict, update: dict):
        document = await self.find_one(query)
        if document is None:
            return type("UpdateResult", (), {"modified_count": 0})()
        document.update(update["$set"])
        return type("UpdateResult", (), {"modified_count": 1})()


class FakeDatabase:
    def __init__(self) -> None:
        self.farmer_id = ObjectId()
        self.farmers = FarmerCollection(self.farmer_id)
        self.documents = DocumentCollection()


def _upload(data: bytes, filename: str = "not-a-pdf.exe") -> UploadFile:
    return UploadFile(filename=filename, file=BytesIO(data))


def test_upload_checks_pdf_content_and_stores_private_metadata_only(tmp_path, monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(
        document_service,
        "get_settings",
        lambda: Settings(upload_directory=str(tmp_path)),
    )
    pdf_content = b"%PDF-1.7\nexample content\n%%EOF"

    document = asyncio.run(
        upload_document(
            database,
            str(database.farmer_id),
            "identity_proof",
            _upload(pdf_content),
            str(ObjectId()),
        )
    )

    assert document["media_type"] == "application/pdf"
    assert document["size_bytes"] == len(pdf_content)
    assert document["status"] == "pending"
    assert "storage_key" not in document
    assert "aadhaar_number" not in document
    assert len(list(tmp_path.iterdir())) == 1
    path, media_type = asyncio.run(get_document_file(database, document["id"]))
    assert path.read_bytes() == pdf_content
    assert media_type == "application/pdf"


@pytest.mark.parametrize(
    "content",
    [b"not a document", b"%PDF-invalid without end marker", b"\x89PNG\r\n\x1a\nnot-png"],
)
def test_upload_rejects_unsupported_or_malformed_content(content: bytes, tmp_path, monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(
        document_service,
        "get_settings",
        lambda: Settings(upload_directory=str(tmp_path)),
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            upload_document(
                database,
                str(database.farmer_id),
                "land_record",
                _upload(content),
                str(ObjectId()),
            )
        )

    assert error.value.status_code == 415
    assert not database.documents.documents
    assert not list(tmp_path.iterdir()) if tmp_path.exists() else True


def test_upload_rejects_over_five_megabytes(tmp_path, monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(
        document_service,
        "get_settings",
        lambda: Settings(upload_directory=str(tmp_path)),
    )
    too_large = b"%PDF-" + (b"x" * MAX_DOCUMENT_BYTES) + b"%%EOF"

    with pytest.raises(HTTPException) as error:
        asyncio.run(
            upload_document(
                database,
                str(database.farmer_id),
                "land_record",
                _upload(too_large),
                str(ObjectId()),
            )
        )

    assert error.value.status_code == 413
    assert not database.documents.documents
    assert not list(tmp_path.iterdir())


def test_staff_review_can_reject_with_reason(tmp_path, monkeypatch) -> None:
    database = FakeDatabase()
    monkeypatch.setattr(
        document_service,
        "get_settings",
        lambda: Settings(upload_directory=str(tmp_path)),
    )
    uploaded = asyncio.run(
        upload_document(
            database,
            str(database.farmer_id),
            "land_record",
            _upload(b"%PDF-1.7\nfield record\n%%EOF"),
            str(ObjectId()),
        )
    )

    reviewed = asyncio.run(
        review_document(
            database,
            uploaded["id"],
            DocumentReviewRequest(status="rejected", reason="Image is unreadable"),
            str(ObjectId()),
        )
    )

    assert reviewed["status"] == "rejected"
    assert reviewed["review_reason"] == "Image is unreadable"
    assert reviewed["reviewed_at"] is not None
