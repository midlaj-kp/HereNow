from datetime import datetime, timedelta
from models.models import Poll, Slot, Code
from schemas.schemas import PollSubmit
from fastapi import HTTPException, status
from services.code_generator_service import get_latest_code

GRACE_SECONDS = 30  # Accept previous code for this many seconds after rotation


async def submit_poll(student_id: str, poll_data: PollSubmit):
    # Find active slot
    active_slots = await Slot.find(Slot.is_active == True).to_list()
    if not active_slots:
        print(f"[Poll] Rejected: No active slots for student {student_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No active slots.")

    slot = active_slots[0]
    slot_id_str = str(slot.id)

    # Get the 2 most recent codes for this slot (current + previous)
    recent_codes = await Code.find(Code.slot_id == slot_id_str).sort("-timestamp").limit(2).to_list()

    if not recent_codes:
        print(f"[Poll] Rejected: No codes generated yet for slot {slot_id_str}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="No active code available.")

    latest_code = recent_codes[0]
    matched_code = None

    # Check current code first
    if latest_code.code == poll_data.code:
        matched_code = latest_code
    # Check previous code within grace window
    elif len(recent_codes) > 1:
        prev_code = recent_codes[1]
        age_of_latest = (datetime.utcnow() - latest_code.timestamp).total_seconds()
        if prev_code.code == poll_data.code and age_of_latest <= GRACE_SECONDS:
            matched_code = prev_code
            print(f"[Poll] Grace period accepted: student {student_id} sent prev code {poll_data.code} ({age_of_latest:.1f}s after rotation)")

    if not matched_code:
        print(f"[Poll] Rejected: Code mismatch. Expected {latest_code.code}, got {poll_data.code}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired code.")

    new_poll = Poll(
        student_id=student_id,
        slot_id=slot_id_str,
        code=matched_code.code,
        timestamp=datetime.utcnow()
    )

    try:
        await new_poll.insert()
    except Exception as e:
        # Unique index on (student_id, slot_id, code) blocks true duplicates.
        # A new code = new unique combination → always allowed.
        err_str = str(e).lower()
        if "duplicate" in err_str or "e11000" in err_str:
            print(f"[Poll] Duplicate blocked by DB index: student={student_id}, code={matched_code.code}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,
                                detail="Poll already submitted for this code.")
        raise  # unexpected DB error

    # Broadcast to live monitor
    from api.websockets import manager
    await manager.broadcast_poll(slot_id_str, new_poll)
    await manager.broadcast_stats(slot_id_str)

    return new_poll
