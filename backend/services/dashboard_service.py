from models.models import Poll, Attendance, Slot, User
from beanie import PydanticObjectId
from services.attendance_service import compute_slot_thresholds


async def get_live_poll_data(slot_id: str):
    polls = await Poll.find(Poll.slot_id == slot_id).to_list()
    student_counts: dict[str, int] = {}
    for poll in polls:
        student_counts[poll.student_id] = student_counts.get(poll.student_id, 0) + 1
    return student_counts


async def get_attendance_summary(slot_id: str):
    attendances = await Attendance.find(Attendance.slot_id == slot_id).to_list()
    passed = len([a for a in attendances if a.status == "PASS"])
    failed = len(attendances) - passed
    return {
        "total": len(attendances),
        "passed": passed,
        "failed": failed,
        "details": attendances
    }


async def get_attendance_records(slot_id: str):
    attendances = await Attendance.find(Attendance.slot_id == slot_id).to_list()
    slot = await Slot.get(PydanticObjectId(slot_id))
    if not slot:
        return []

    # Use the single source-of-truth formula
    total_intervals, required_polls = compute_slot_thresholds(slot)

    duration_min = (slot.end_time - slot.start_time).total_seconds() / 60

    records = []
    for a in attendances:
        # Resolve student name
        user = await User.find_one(User.username == a.student_id)
        if not user:
            try:
                user = await User.get(PydanticObjectId(a.student_id))
            except Exception:
                pass

        student_name = user.full_name if user and user.full_name else a.student_id
        roll_no = user.username if user else a.student_id

        # Percentage = polls attended / total possible windows × 100  (floor to 2dp)
        percentage = round((a.poll_count / total_intervals) * 100, 2) if total_intervals > 0 else 0.0

        records.append({
            "student_id": a.student_id,
            "student_name": student_name,
            "roll_no": roll_no,
            "polls_attended": a.poll_count,
            "polls_required": required_polls,
            "polls_total": total_intervals,
            "percentage": percentage,
            "status": a.status,
            # Slot meta for context
            "slot_title": slot.title,
            "slot_duration_min": round(duration_min, 1),
            "slot_frequency_min": slot.frequency,
            "min_poll_ratio": slot.min_poll_ratio,
        })

    # Sort: PASS first, then FAIL; within each group sort by percentage desc
    records.sort(key=lambda r: (0 if r["status"] == "PASS" else 1, -r["percentage"]))

    # Aggregate summary appended at end for convenience
    passed = sum(1 for r in records if r["status"] == "PASS")
    failed = len(records) - passed

    return {
        "slot_id": slot_id,
        "slot_title": slot.title,
        "duration_min": round(duration_min, 1),
        "frequency_min": slot.frequency,
        "total_windows": total_intervals,
        "required_polls": required_polls,
        "min_poll_ratio_pct": round(slot.min_poll_ratio * 100, 1),
        "total_students": len(records),
        "passed": passed,
        "failed": failed,
        "students": records
    }
