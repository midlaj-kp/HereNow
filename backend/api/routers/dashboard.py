from fastapi import APIRouter
from services.dashboard_service import get_live_poll_data, get_attendance_summary, get_attendance_records
from services.attendance_service import evaluate_attendance

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/{slot_id}/live")
async def live_data(slot_id: str):
    return await get_live_poll_data(slot_id)


@router.get("/{slot_id}/summary")
async def summary_data(slot_id: str):
    return await get_attendance_summary(slot_id)


@router.get("/attendance/{slot_id}")
async def attendance_records(slot_id: str):
    return await get_attendance_records(slot_id)


@router.post("/{slot_id}/finalize")
async def finalize_attendance_endpoint(slot_id: str):
    return await evaluate_attendance(slot_id)
