from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from core.config import settings
import models.models as m


async def init_db():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.DATABASE_NAME]

    await init_beanie(
        database=db,
        document_models=[
            m.User,
            m.Slot,
            m.Device,
            m.Code,
            m.Poll,
            m.Attendance
        ]
    )
    
    # Reset all devices to offline on startup
    await m.Device.find_all().set({m.Device.is_online: False})

