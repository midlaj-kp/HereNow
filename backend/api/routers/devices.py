from fastapi import APIRouter
from schemas.schemas import DeviceRegister
from services.device_service import register_device, get_all_devices

router = APIRouter(prefix="/devices", tags=["Devices"])


@router.post("")
async def register(device_data: DeviceRegister):
    return await register_device(device_data.device_id, device_data.room)


@router.get("")
async def list_devices():
    return await get_all_devices()
