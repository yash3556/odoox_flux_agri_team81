from datetime import datetime, timezone
from decimal import Decimal

from bson import ObjectId
from bson.decimal128 import Decimal128
from bson.errors import InvalidId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.modules.fields.schemas import FieldUpdate


def _decimal_float(document: dict, *keys: str) -> dict:
    result = serialize_document(document)
    if "farmer_id" in result:
        result["farmer_id"] = str(result["farmer_id"])
    for key in keys:
        value = result.get(key)
        if isinstance(value, Decimal128):
            result[key] = float(value.to_decimal())
    return result


async def _require_field(
    database: AsyncDatabase, farmer_id: str, field_id: str
) -> dict:
    try:
        farmer_oid = ObjectId(farmer_id)
        field_oid = ObjectId(field_id)
    except InvalidId:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_FIELD_ID", "message": "Field ID is invalid."},
        ) from None
    document = await database.fields.find_one(
        {"_id": field_oid, "farmer_id": farmer_oid}
    )
    if document is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "FIELD_NOT_FOUND",
                "message": "The field was not found for this farmer.",
            },
        )
    return document


async def get_farmer_field(
    database: AsyncDatabase, farmer_id: str, field_id: str
) -> dict:
    document = await _require_field(database, farmer_id, field_id)
    return _decimal_float(
        document, "area_value", "conversion_acres_per_unit", "area_acres"
    )


async def update_farmer_field(
    database: AsyncDatabase,
    farmer_id: str,
    field_id: str,
    payload: FieldUpdate,
) -> dict:
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "EMPTY_FIELD_UPDATE",
                "message": "Provide at least one field change.",
            },
        )
    document = await _require_field(database, farmer_id, field_id)
    area_value = changes.pop("area_value", None)
    area_unit = changes.pop("area_unit", None)
    district_change = changes.pop("district", None)
    area_value = (
        area_value if area_value is not None else document["area_value"].to_decimal()
    )
    area_unit = area_unit if area_unit is not None else document["area_unit"]
    district = district_change if district_change is not None else document["district"]
    if district_change is not None:
        changes["district"] = district_change
    factor = await _conversion_factor(database, area_unit, district)
    area_decimal = Decimal(str(area_value))
    changes.update(
        {
            "area_value": Decimal128(str(area_decimal)),
            "area_unit": area_unit,
            "conversion_acres_per_unit": Decimal128(str(factor)),
            "area_acres": Decimal128(str(area_decimal * factor)),
            "updated_at": datetime.now(timezone.utc),
        }
    )
    field_oid = ObjectId(field_id)
    result = await database.fields.update_one(
        {"_id": field_oid, "farmer_id": ObjectId(farmer_id)},
        {"$set": changes},
    )
    if result.matched_count == 0:
        raise HTTPException(
            status_code=404,
            detail={"code": "FIELD_NOT_FOUND", "message": "Field was not found."},
        )
    return await get_farmer_field(database, farmer_id, field_id)


async def _conversion_factor(
    database: AsyncDatabase, area_unit: str, district: str
) -> Decimal:
    # Acre fields use an identity factor; bigha requires district configuration.
    if area_unit != "bigha":
        return Decimal("1")
    conversion = await database.district_conversions.find_one(
        {"district_key": district.strip().casefold()}
    )
    if conversion is None:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "BIGHA_CONVERSION_NOT_CONFIGURED",
                "message": f"No bigha conversion is configured for {district}.",
            },
        )
    return conversion["bigha_acres"].to_decimal()


async def delete_farmer_field(
    database: AsyncDatabase, farmer_id: str, field_id: str
) -> None:
    await _require_field(database, farmer_id, field_id)
    field_oid = ObjectId(field_id)
    booking = await database.booking_requests.find_one({"field_id": field_oid})
    if booking is not None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "FIELD_HAS_BOOKINGS",
                "message": "A field with booking history cannot be deleted.",
            },
        )
    await database.fields.delete_one(
        {"_id": field_oid, "farmer_id": ObjectId(farmer_id)}
    )
