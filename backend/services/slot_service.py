from models.models import Slot
from schemas.schemas import SlotCreate


async def create_slot(slot_data: SlotCreate) -> Slot:
    new_slot = Slot(
        title=slot_data.title,
        room=slot_data.room,
        start_time=slot_data.start_time,
        end_time=slot_data.end_time,
        frequency=slot_data.frequency,
        min_poll_ratio=slot_data.min_poll_ratio,
        is_active=False
    )
    await new_slot.insert()
    return new_slot


async def get_active_slots() -> list[Slot]:
    return await Slot.find(Slot.is_active == True).to_list()


async def get_all_slots() -> list[Slot]:
    return await Slot.find_all().to_list()


async def get_slot(slot_id: str) -> Slot | None:
    from beanie import PydanticObjectId
    return await Slot.get(PydanticObjectId(slot_id))


async def activate_slot(slot_id: str):
    from beanie import PydanticObjectId
    from services.code_generator_service import generate_and_store_code
    from api.websockets import broadcast_code_to_devices
    from worker.scheduler import schedule_slot_termination

    slot = await Slot.get(PydanticObjectId(slot_id))
    if slot:
        slot.is_active = True
        await slot.save()

        # Instantly generate the first code upon activation
        code_record = await generate_and_store_code(str(slot.id))
        await broadcast_code_to_devices(str(slot.id), code_record.code, room=slot.room, frequency=slot.frequency)

        # Schedule exact termination at slot.end_time
        schedule_slot_termination(slot)

    return slot


async def terminate_slot(slot_id: str):
    from beanie import PydanticObjectId
    slot = await Slot.get(PydanticObjectId(slot_id))
    if slot:
        slot.is_active = False
        await slot.save()
    return slot


async def delete_slot(slot_id: str) -> bool:
    from beanie import PydanticObjectId
    from models.models import Code, Poll, Attendance
    
    slot = await Slot.get(PydanticObjectId(slot_id))
    if not slot:
        return False
        
    # Delete the slot
    await slot.delete()
    
    # Delete all associated data
    await Code.find(Code.slot_id == slot_id).delete()
    await Poll.find(Poll.slot_id == slot_id).delete()
    await Attendance.find(Attendance.slot_id == slot_id).delete()
    
    return True
