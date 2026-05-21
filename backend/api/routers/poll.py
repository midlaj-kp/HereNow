from fastapi import APIRouter
from schemas.schemas import PollSubmit
from services.poll_service import submit_poll

router = APIRouter(prefix="/poll", tags=["Poll"])


@router.post("")
async def poll_endpoint(student_id: str, poll_data: PollSubmit):
    await submit_poll(student_id, poll_data)
    return {"message": "Poll submitted successfully"}
