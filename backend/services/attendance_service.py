import math
from models.models import Slot, Poll, Attendance
from beanie import PydanticObjectId


def compute_slot_thresholds(slot):
    """
    Formula:
      duration_min    = (end_time - start_time) in minutes
      total_intervals = floor(duration_min / frequency)
      required_polls  = ceil(total_intervals * min_poll_ratio)  ← display only

    Pass/Fail decision is made by comparing the student's actual
    attendance percentage against min_poll_ratio directly, so that
    floor-rounding of required_polls never silently lowers the threshold.

    Example:
      2 min, freq=1 → total_intervals = 2
      threshold=75% → required_polls (display) = ceil(1.5) = 2
      Student with 1/2 polls → 50.0% < 75% → FAIL  ✓
    """
    duration_min = (slot.end_time - slot.start_time).total_seconds() / 60
    if duration_min <= 0:
        duration_min = 60.0

    total_intervals = math.floor(duration_min / slot.frequency)
    total_intervals = max(total_intervals, 1)          # at least 1 poll window

    # ceil so the display label never shows a number lower than the real threshold
    required_polls = math.ceil(total_intervals * slot.min_poll_ratio)
    required_polls = max(required_polls, 1)            # minimum 1 poll required

    return total_intervals, required_polls


async def evaluate_attendance(slot_id: str):
    slot = await Slot.get(PydanticObjectId(slot_id))
    if not slot:
        return None

    total_intervals, required_polls = compute_slot_thresholds(slot)

    print(
        f"[Attendance] Slot '{slot.title}' | "
        f"Duration: {(slot.end_time - slot.start_time).total_seconds()/60:.1f} min | "
        f"Freq: {slot.frequency} min | "
        f"Total windows: {total_intervals} | "
        f"Required polls (>={slot.min_poll_ratio*100:.0f}%): {required_polls}"
    )

    # Count polls per student
    polls = await Poll.find(Poll.slot_id == slot_id).to_list()
    student_poll_counts: dict[str, int] = {}
    for poll in polls:
        student_poll_counts[poll.student_id] = student_poll_counts.get(poll.student_id, 0) + 1

    # Clear old records and re-evaluate
    await Attendance.find(Attendance.slot_id == slot_id).delete()

    attendances = []
    pass_threshold_pct = slot.min_poll_ratio * 100  # e.g. 0.75 → 75.0
    for student_id, count in student_poll_counts.items():
        percentage = round((count / total_intervals) * 100, 2)
        # Compare actual percentage directly — avoids rounding errors from integer required_polls
        status = "PASS" if percentage >= pass_threshold_pct else "FAIL"
        attendance_record = Attendance(
            student_id=student_id,
            slot_id=slot_id,
            poll_count=count,
            status=status
        )
        await attendance_record.insert()
        attendances.append(attendance_record)
        print(
            f"[Attendance] {student_id} | Polled: {count}/{total_intervals} | "
            f"{percentage}% | {status}"
        )

    return attendances
