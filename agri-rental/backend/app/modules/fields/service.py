from datetime import datetime, timezone
from decimal import Decimal

from bson import ObjectId
from bson.decimal128 import Decimal128
from bson.errors import InvalidId
from fastapi import HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import serialize_document
from app.modules.fields.schemas import DistrictConversionUpdate, FieldCreate


def _decimal_float(document: dict, *keys: str) -> dict:
    result = serialize_document(document)
    if "farmer_id" in result:
        result["farmer_id"] = str(result["farmer_id"])
    for key in keys:
        value = result.get(key)
        if isinstance(value, Decimal128):
            result[key] = float(value.to_decimal())
    return result


async def set_district_conversion(
    database: AsyncDatabase,
    district: str,
    payload: DistrictConversionUpdate,
    actor_id: str,
) -> dict:
    name = district.strip()
    if not name:
        raise HTTPException(
            status_code=422,
            detail={"code": "INVALID_DISTRICT", "message": "District must not be blank."},
        )
    updated_at = datetime.now(timezone.utc)
    conversion = Decimal128(str(Decimal(str(payload.bigha_acres))))
    document = {
        "district": name,
        "district_key": name.casefold(),
        "bigha_acres": conversion,
        "source_note": payload.source_note.strip(),
        "updated_at": updated_at,
        "updated_by": ObjectId(actor_id),
    }
    await database.district_conversions.update_one(
        {"district_key": document["district_key"]},
        {"$set": document},
        upsert=True,
    )
    return _decimal_float(document, "bigha_acres")


async def get_district_conversion(database: AsyncDatabase, district: str) -> dict:
    name = district.strip()
    if not name:
        raise HTTPException(
            status_code=400,
            detail={"code": "INVALID_DISTRICT", "message": "District must not be blank."},
        )
    document = await database.district_conversions.find_one(
        {"district_key": name.casefold()}
    )
    if document is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "DISTRICT_CONVERSION_NOT_FOUND",
                "message": "No bigha conversion is configured for this district.",
            },
        )
    return _decimal_float(document, "bigha_acres")


async def create_field(database: AsyncDatabase, farmer_id: str, payload: FieldCreate) -> dict:
    try:
        farmer_oid = ObjectId(farmer_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_FARMER_ID", "message": "Farmer ID is invalid."},
        ) from None
    farmer = await database.farmers.find_one({"_id": farmer_oid})
    if farmer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "FARMER_NOT_FOUND", "message": "Farmer was not found."},
        )
    if payload.area_unit == "bigha":
        conversion = await database.district_conversions.find_one(
            {"district_key": farmer["district"].strip().casefold()}
        )
        if conversion is None:
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "BIGHA_CONVERSION_NOT_CONFIGURED",
                    "message": f"No bigha conversion is configured for {farmer['district']}.",
                },
            )
        factor = conversion["bigha_acres"].to_decimal()
    else:
        factor = Decimal("1")
    area_value = Decimal(str(payload.area_value))
    area_acres = area_value * factor
    document = {
        "farmer_id": farmer_oid,
        "name": payload.name.strip(),
        "village": farmer["village"],
        "district": farmer["district"],
        "area_value": Decimal128(str(area_value)),
        "area_unit": payload.area_unit,
        "conversion_acres_per_unit": Decimal128(str(factor)),
        "area_acres": Decimal128(str(area_acres)),
        "crop": payload.crop.strip(),
        "created_at": datetime.now(timezone.utc),
    }
    result = await database.fields.insert_one(document)
    document["_id"] = result.inserted_id
    return _decimal_float(
        document, "area_value", "conversion_acres_per_unit", "area_acres"
    )


async def list_farmer_fields(database: AsyncDatabase, farmer_id: str) -> list[dict]:
    try:
        farmer_oid = ObjectId(farmer_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_FARMER_ID", "message": "Farmer ID is invalid."},
        ) from None
    if await database.farmers.find_one({"_id": farmer_oid}, {"_id": 1}) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "FARMER_NOT_FOUND", "message": "Farmer was not found."},
        )
    cursor = database.fields.find({"farmer_id": farmer_oid}).sort("created_at", 1)
    documents = await cursor.to_list(length=500)
    return [
        _decimal_float(
            document, "area_value", "conversion_acres_per_unit", "area_acres"
        )
        for document in documents
    ]
