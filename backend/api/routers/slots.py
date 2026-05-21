from fastapi import APIRouter, HTTPException
from schemas.schemas import SlotCreate
from services.slot_service import create_slot, get_active_slots, get_all_slots, get_slot, activate_slot, terminate_slot, delete_slot

router = APIRouter(prefix="/slots", tags=["Slots"])


@router.post("")
async def create_slot_endpoint(slot_data: SlotCreate):
    return await create_slot(slot_data)


@router.get("")
async def list_all_slots():
    return await get_all_slots()


@router.get("/active")
async def list_active_slots():
    return await get_active_slots()


@router.get("/{slot_id}")
async def get_single_slot(slot_id: str):
    slot = await get_slot(slot_id)
    if not slot:
        raise HTTPException(status_code=404, detail="Slot not found")
    return slot


@router.post("/{slot_id}/activate")
async def activate_slot_endpoint(slot_id: str):
    return await activate_slot(slot_id)


@router.post("/{slot_id}/terminate")
async def terminate_slot_endpoint(slot_id: str):
    return await terminate_slot(slot_id)


@router.delete("/{slot_id}")
async def delete_slot_endpoint(slot_id: str):
    success = await delete_slot(slot_id)
    if not success:
        raise HTTPException(status_code=404, detail="Slot not found")
    return {"message": "Slot and all related data deleted successfully"}
