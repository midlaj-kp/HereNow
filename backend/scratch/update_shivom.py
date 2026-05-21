import asyncio
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.database import init_db
from models.models import User

async def fix():
    await init_db()
    user = await User.find_one(User.username == "12221781")
    if user:
        user.full_name = "Shivom Chauhan"
        await user.save()
        print(f"✅ Updated: {user.username} → {user.full_name}")
    else:
        print("⚠️  Student 12221781 not found in DB. Running seed instead...")
        from core.security import get_password_hash
        new_student = User(
            username="12221781",
            hashed_password=get_password_hash("password123"),
            role="student",
            full_name="Shivom Chauhan"
        )
        await new_student.insert()
        print("✅ Inserted: Shivom Chauhan (12221781)")

if __name__ == "__main__":
    asyncio.run(fix())
