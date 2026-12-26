from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

DocumentType = Literal["land_record", "identity_proof"]
ReviewStatus = Literal["approved", "rejected"]


class DocumentResponse(BaseModel):
    id: str
    farmer_id: str
    document_type: DocumentType
    media_type: Literal["image/jpeg", "image/png", "application/pdf"]
    size_bytes: int
    status: Literal["pending", "approved", "rejected"]
    review_reason: str | None
    uploaded_at: datetime
    reviewed_at: datetime | None


class DocumentReviewRequest(BaseModel):
    status: ReviewStatus
    reason: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def rejected_document_needs_reason(self) -> "DocumentReviewRequest":
        if self.reason is not None:
            self.reason = self.reason.strip() or None
        if self.status == "rejected" and not self.reason:
            raise ValueError("A reason is required when rejecting a document.")
        return self
