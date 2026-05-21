import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from models.models import Slot, Code, Poll, User, Device
from core.config import settings

async def check_db():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    await init_beanie(database=client[settings.DATABASE_NAME], document_models=[User, Slot, Device, Poll, Code])

    print("--- Devices ---")
    devices = await Device.find_all().to_list()
    print(f"Total Devices: {len(devices)}")
    for d in devices:
        print(f" - Device ID: {d.device_id}, Room: {d.room}, Online: {d.is_online}")

    print("\n--- Active Slots ---")
    active_slots = await Slot.find(Slot.is_active == True).to_list()
    print(f"Active Slots Found: {len(active_slots)}")
    for s in active_slots:
        print(f" - ID: {s.id}, Title: {s.title}, Room: {s.room}")

if __name__ == "__main__":
    asyncio.run(check_db())
