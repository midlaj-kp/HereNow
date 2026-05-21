from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.date import DateTrigger
from models.models import Slot
from services.code_generator_service import generate_and_store_code
from api.websockets import broadcast_code_to_devices

scheduler = AsyncIOScheduler()


async def terminate_slot_exactly(slot_id: str, slot_title: str):
    """
    Fired at exactly slot.end_time via a DateTrigger.
    Terminates the slot and generates the attendance report immediately.
    """
    from services.attendance_service import evaluate_attendance

    slot = await Slot.find_one(Slot.id == slot_id)  # type: ignore[arg-type]
    if not slot:
        # Try by string id via beanie
        from beanie import PydanticObjectId
        try:
            slot = await Slot.get(PydanticObjectId(slot_id))
        except Exception:
            pass

    if slot and slot.is_active:
        slot.is_active = False
        await slot.save()
        print(f"[Scheduler] ⏹ Slot '{slot_title}' terminated at exact end_time")

        result = await evaluate_attendance(slot_id)
        print(
            f"[Scheduler] 📋 Attendance report for '{slot_title}': "
            f"{len(result) if result else 0} students evaluated"
        )
    else:
        print(f"[Scheduler] Slot '{slot_title}' already inactive — skipping exact-terminate")


def schedule_slot_termination(slot):
    """
    Schedule a one-shot DateTrigger job to fire at exactly slot.end_time (UTC).
    Call this whenever a slot is activated (manually or auto).
    """
    from datetime import datetime, timezone
    slot_id = str(slot.id)
    job_id = f"terminate_{slot_id}"

    # Remove existing termination job for this slot (if re-activated)
    try:
        scheduler.remove_job(job_id)
    except Exception:
        pass

    end_time_utc = slot.end_time
    # Ensure end_time is tz-aware for APScheduler
    if end_time_utc.tzinfo is None:
        end_time_utc = end_time_utc.replace(tzinfo=timezone.utc)

    now_utc = datetime.now(timezone.utc)
    if end_time_utc <= now_utc:
        # Already past — terminate immediately
        print(f"[Scheduler] end_time already passed for '{slot.title}', terminating now")
        scheduler.add_job(
            terminate_slot_exactly,
            trigger="date",
            run_date=now_utc,
            args=[slot_id, slot.title],
            id=job_id,
            replace_existing=True,
            misfire_grace_time=30
        )
        return

    scheduler.add_job(
        terminate_slot_exactly,
        trigger=DateTrigger(run_date=end_time_utc),
        args=[slot_id, slot.title],
        id=job_id,
        replace_existing=True,
        misfire_grace_time=30
    )
    print(f"[Scheduler] ⏰ Exact termination scheduled for '{slot.title}' at {end_time_utc.isoformat()}")


async def generate_codes_for_active_slots():
    from datetime import datetime, timedelta
    from services.code_generator_service import get_latest_code

    now = datetime.utcnow()

    # 1. Auto-activate scheduled slots whose start_time has arrived
    pending_slots = await Slot.find(Slot.is_active == False).to_list()
    for slot in pending_slots:
        if slot.start_time <= now < slot.end_time:
            print(f"[Scheduler] ▶ Auto-activating slot: {slot.title}")
            slot.is_active = True
            await slot.save()
            # Generate first code immediately on activation
            code_record = await generate_and_store_code(str(slot.id))
            await broadcast_code_to_devices(str(slot.id), code_record.code, room=slot.room, frequency=slot.frequency)
            # Schedule exact termination at end_time
            schedule_slot_termination(slot)

    # 2. Fallback safety check — terminate any active slot past end_time
    #    (covers edge cases like server restart during a running slot)
    active_slots = await Slot.find(Slot.is_active == True).to_list()
    for slot in active_slots:
        if now >= slot.end_time:
            print(f"[Scheduler] 🔁 Fallback terminating overdue slot: {slot.title}")
            from services.attendance_service import evaluate_attendance
            slot_id_str = str(slot.id)
            slot.is_active = False
            await slot.save()
            result = await evaluate_attendance(slot_id_str)
            print(f"[Scheduler] 📋 Report generated: {len(result) if result else 0} students")

    # 3. Rotate codes for currently active slots
    active_slots = await Slot.find(Slot.is_active == True).to_list()
    for slot in active_slots:
        last_code = await get_latest_code(str(slot.id))

        should_generate = False
        if not last_code:
            should_generate = True
        else:
            elapsed = datetime.utcnow() - last_code.timestamp
            if elapsed >= timedelta(minutes=slot.frequency):
                should_generate = True

        if should_generate:
            code_record = await generate_and_store_code(str(slot.id))
            print(f"[Scheduler] 🔄 Rotating code: {code_record.code} for slot '{slot.title}' (Every {slot.frequency}m)")
            await broadcast_code_to_devices(str(slot.id), code_record.code, room=slot.room, frequency=slot.frequency)


def start_scheduler():
    scheduler.add_job(
        generate_codes_for_active_slots,
        trigger=IntervalTrigger(seconds=10),
        id="code_generator_job",
        name="Dynamic Code Rotation Scheduler",
        replace_existing=True,
        max_instances=2,
        misfire_grace_time=10
    )
    scheduler.start()
    print("[Scheduler] Started — 10s polling + exact DateTrigger termination")
