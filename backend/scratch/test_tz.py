import asyncio
from datetime import datetime
from models.models import Slot
from core.database import init_db

async def main():
    await init_db()
    slots = await Slot.find_all().to_list()
    if slots:
        print(repr(slots[-1].start_time))
    print(repr(datetime.utcnow()))

if __name__ == "__main__":
    asyncio.run(main())
