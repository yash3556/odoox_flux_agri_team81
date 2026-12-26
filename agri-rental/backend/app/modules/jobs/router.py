from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, File, Path, Query, UploadFile, status
from fastapi.responses import FileResponse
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
from app.modules.jobs.service import (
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
) -> list[JobResponse]:
    return await list_jobs(database, status)


@router.get("/operator/{operator_id}", response_model=list[JobResponse])
async def get_operator_jobs(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    operator_id: str = Path(min_length=1, max_length=50),
    day: date | None = Query(default=None),
) -> list[JobResponse]:
    return await list_operator_jobs(database, operator_id, day)


@router.get("/{job_id}", response_model=JobResponse)
async def read_job(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    return await get_job(database, job_id)


@router.patch("/{job_id}/start", response_model=JobResponse)
async def start_job_route(
    payload: JobStart,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    return await start_job(database, job_id, payload)


@router.patch("/{job_id}/readings", response_model=JobResponse)
async def record_readings(
    payload: JobReadings,
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> JobResponse:
    return await record_job_readings(database, job_id, payload)


@router.post("/{job_id}/completion-photo", response_model=JobResponse)
async def add_completion_photo(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    job_id: str = Path(min_length=1, max_length=50),
    file: UploadFile = File(...),
) -> JobResponse:
    return await upload_completion_photo(database, job_id, file)


@router.get("/{job_id}/completion-photo")
async def read_completion_photo(
    database: Annotated[AsyncDatabase, Depends(get_database)],
    _: StaffUser,
    job_id: str = Path(min_length=1, max_length=50),
) -> FileResponse:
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
