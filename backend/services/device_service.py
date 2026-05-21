from models.models import Device


async def register_device(device_id: str, room: str):
    device = await Device.find_one(Device.device_id == device_id)
    if device:
        device.room = room
        device.is_online = True
        await device.save()
    else:
        device = Device(device_id=device_id, room=room, is_online=True)
        await device.insert()
    return device


async def get_all_devices() -> list[Device]:
    return await Device.find_all().to_list()
