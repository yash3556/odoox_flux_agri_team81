from datetime import date, datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Path, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_database
from app.core.permissions import CurrentUser, require_roles
from app.modules.jobs.schemas import (
    FarmerConfirmationCreate,
    JobCreate,
    JobReadings,
    JobResponse,
    JobStart,
)
from app.modules.jobs.enrichment import accept_assigned_job, enrich_jobs
from app.modules.jobs.service import (
    _job_view,
    _require_job,
    complete_job,
    confirm_farmer,
    create_job,
    get_completion_photo,
    get_job,
    list_jobs,
    list_operator_jobs,
    record_job_readings,
    start_job,
    upload_completion_photo,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])
StaffUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff"))]
FieldUser = Annotated[CurrentUser, Depends(require_roles("admin", "staff", "operator"))]


class JobDelayCreate(BaseModel):
    reason: str = Field(min_length=3, max_length=500)
    estimated_delay_minutes: int = Field(ge=0, le=10_080)


async def _ensure_operator_owns_job(database: AsyncDatabase, user: CurrentUser, job_id: str) -> None:
    if user.role != "operator":
        return
    job = await _require_job(database, job_id)
    if not user.operator_id or str(job.get("operator_id")) != user.operator_id:
        raise HTTPException(status_code=403, detail={"code": "JOB_ACCESS_DENIED", "message": "Operators can only access their own assigned jobs."})


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def add_job(
    payload: JobCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
) -> JobResponse:
    return await create_job(database, payload)


@router.get("", response_model=list[JobResponse])
async def get_jobs(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    status: str | None = Query(default=None),
    day: date | None = Query(default=None),
) -> list[JobResponse]:
    jobs = await list_jobs(database, status, day)
    return await enrich_jobs(database, jobs)


@router.get("/operator/{operator_id}", response_model=list[JobResponse])
async def get_operator_jobs(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
    operator_id: str = Path(min_length=1, max_length=50),
    day: date | None = Query(default=None),
) -> list[JobResponse]:
    if user.role == "operator" and user.operator_id != operator_id:
        raise HTTPException(status_code=403, detail={"code": "OPERATOR_SCOPE_DENIED", "message": "You can only view your own assigned jobs."})
    jobs = await list_operator_jobs(database, operator_id, day)
    return await enrich_jobs(database, jobs)


@router.get("/{job_id}", response_model=JobResponse)
async def read_job(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    await _ensure_operator_owns_job(database, user, job_id)
    job = await get_job(database, job_id)
    return (await enrich_jobs(database, [job]))[0]


@router.patch("/{job_id}/accept", response_model=JobResponse)
async def accept_job_route(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    await _ensure_operator_owns_job(database, user, job_id)
    job = await _require_job(database, job_id)
    updated = await accept_assigned_job(database, job)
    return (await enrich_jobs(database, [_job_view(updated)]))[0]


@router.patch("/{job_id}/start", response_model=JobResponse)
async def start_job_route(
    payload: JobStart,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    await _ensure_operator_owns_job(database, user, job_id)
    return await start_job(database, job_id, payload)


@router.patch("/{job_id}/readings", response_model=JobResponse)
async def record_readings(
    payload: JobReadings,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    await _ensure_operator_owns_job(database, user, job_id)
    return await record_job_readings(database, job_id, payload)


@router.post("/{job_id}/completion-photo", response_model=JobResponse)
async def add_completion_photo(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
    job_id: str = Path(min_length=1, max_length=50),
    file: UploadFile = File(...),
) -> JobResponse:
    await _ensure_operator_owns_job(database, user, job_id)
    return await upload_completion_photo(database, job_id, file)


@router.patch("/{job_id}/delay")
async def report_job_delay(
    payload: JobDelayCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> dict:
    await _ensure_operator_owns_job(database, user, job_id)
    job = await _require_job(database, job_id)
    now = datetime.now(timezone.utc)
    entry = {"reason": payload.reason, "estimated_delay_minutes": payload.estimated_delay_minutes, "reported_by": user.id, "reported_at": now}
    await database.jobs.update_one({"_id": job["_id"]}, {"$push": {"delay_reports": entry}, "$set": {"updated_at": now}})
    return _job_view(await database.jobs.find_one({"_id": job["_id"]}))


@router.get("/{job_id}/completion-photo")
async def read_completion_photo(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    user: FieldUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> FileResponse:
    await _ensure_operator_owns_job(database, user, job_id)
    file_path, media_type = await get_completion_photo(database, job_id)
    return FileResponse(
        file_path,
        media_type=media_type,
        filename=file_path.name,
        content_disposition_type="attachment",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.patch("/{job_id}/farmer-confirmation", response_model=JobResponse)
async def confirm_job(
    payload: FarmerConfirmationCreate,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    return await confirm_farmer(database, job_id, payload)


@router.post("/{job_id}/complete", response_model=JobResponse)
async def complete_job_route(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    return await complete_job(database, job_id)
