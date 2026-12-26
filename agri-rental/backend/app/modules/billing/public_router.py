import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.billing.gateway_service import (
    create_gateway_order,
    settle_verified_gateway_payment,
    verify_razorpay_signature,
    verify_razorpay_webhook,
)
from app.modules.billing.payment_links import (
    create_invoice_link,
    resolve_invoice_link,
    revoke_invoice_links,
)
from app.modules.billing.payments_service import render_invoice_html

router = APIRouter(prefix="/billing", tags=["billing-links-gateway"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]


class OrderRequest(BaseModel):
    amount_paise: int = Field(gt=0, le=100_000_000)


class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str = Field(min_length=4, max_length=120)
    razorpay_payment_id: str = Field(min_length=4, max_length=120)
    razorpay_signature: str = Field(min_length=10, max_length=256)
    amount_paise: int = Field(gt=0, le=100_000_000)


@router.post("/bills/{bill_id}/payment-link")
async def generate_payment_link(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> dict:
    return await create_invoice_link(database, bill_id, user)


@router.delete("/bills/{bill_id}/payment-link")
async def revoke_payment_links_route(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: StaffUser,
    bill_id: str = Path(min_length=1, max_length=50),
) -> dict:
    return await revoke_invoice_links(database, bill_id, user)


@router.get("/public/invoices/{token}")
async def read_public_invoice(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    token: str = Path(min_length=16, max_length=200),
) -> dict:
    return await resolve_invoice_link(database, token)


@router.get("/public/invoices/{token}/receipt", response_class=HTMLResponse)
async def public_invoice_receipt(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    token: str = Path(min_length=16, max_length=200),
) -> HTMLResponse:
    resolved = await resolve_invoice_link(database, token)
    return HTMLResponse(await render_invoice_html(database, resolved["invoice"]["id"]))


@router.post("/public/invoices/{token}/order")
async def public_create_order(
    payload: OrderRequest,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    token: str = Path(min_length=16, max_length=200),
) -> dict:
    resolved = await resolve_invoice_link(database, token)
    return await create_gateway_order(database, resolved["invoice"], payload.amount_paise)


@router.post("/public/invoices/{token}/verify")
async def public_verify_payment(
    payload: VerifyPaymentRequest,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    token: str = Path(min_length=16, max_length=200),
) -> dict:
    resolved = await resolve_invoice_link(database, token)
    settings = get_settings()
    if not settings.razorpay_key_secret:
        raise HTTPException(status_code=503, detail={"code": "GATEWAY_NOT_CONFIGURED", "message": "Razorpay secret is not configured."})
    valid = verify_razorpay_signature(
        payload.razorpay_order_id,
        payload.razorpay_payment_id,
        payload.razorpay_signature,
        settings.razorpay_key_secret.get_secret_value(),
    )
    if not valid:
        raise HTTPException(status_code=400, detail={"code": "INVALID_SIGNATURE", "message": "Payment signature verification failed."})
    return await settle_verified_gateway_payment(
        database,
        resolved["invoice"]["id"],
        payload.razorpay_order_id,
        payload.razorpay_payment_id,
        payload.amount_paise,
        source="razorpay_checkout",
    )


@router.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    database: Annotated[AsyncDatabase, Depends(get_database)],
) -> dict:
    settings = get_settings()
    if not settings.razorpay_webhook_secret:
        raise HTTPException(status_code=503, detail={"code": "WEBHOOK_NOT_CONFIGURED", "message": "RAZORPAY_WEBHOOK_SECRET is not configured."})
    raw_body = await request.body()
    sig = request.headers.get("X-Razorpay-Signature", "")
    if not verify_razorpay_webhook(raw_body, sig, settings.razorpay_webhook_secret.get_secret_value()):
        raise HTTPException(status_code=400, detail={"code": "INVALID_WEBHOOK_SIGNATURE", "message": "Invalid webhook signature."})
    event = json.loads(raw_body.decode("utf-8"))
    event_type = event.get("event")
    entity = (event.get("payload", {}).get("payment", {}).get("entity", {}))
    if event_type == "payment.captured":
        bill_id = (entity.get("notes") or {}).get("bill_id")
        if not bill_id:
            return {"status": "ignored", "reason": "missing_bill_id"}
        result = await settle_verified_gateway_payment(
            database, bill_id, entity.get("order_id", ""), entity.get("id", ""), int(entity.get("amount", 0)), source="razorpay_webhook"
        )
        return {"status": "processed", **result}
    return {"status": "ignored", "event": event_type}
