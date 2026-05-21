import asyncio
from core.database import init_db
from models.models import User
from core.security import get_password_hash

students = [
    { "name": 'Midlaj kp', "studentId": '12212894', "email": 'midlaj@example.com' },
    { "name": 'Abel Joy', "studentId": '12205763', "email": 'abel@example.com' },
    { "name": 'Yadhu Krishnan', "studentId": '12211253', "email": 'yadhu@example.com' },
    { "name": 'Shivom Chauhan', "studentId": '12221781', "email": 'shivom@example.com' },
    { "name": 'Bavya lakshmi OS', "studentId": '12205644', "email": 'bavya@example.com' },
    { "name": 'Shyam Kishore', "studentId": '12216681', "email": 'shiv7am@example.com' },
    { "name": 'Anjali Vijay', "studentId": '12200937', "email": 'bavya6@example.com' },
    { "name": 'Chebrolu Dhanuh', "studentId": '12303202', "email": 'shiva4m@example.com' },
    { "name": 'Siddharth Singh', "studentId": '12307528', "email": 'bavy2a@example.com' },
    { "name": 'Harish.R', "studentId": '12205829', "email": 'bavya1@example.com' },
    { "name": 'Rajiv Kumar', "studentId": '12216447', "email": 'bavya2@example.com' },
    { "name": 'Chintu ', "studentId": '12201475', "email": 'bavya3@example.com' },
    { "name": 'Neha ', "studentId": '12207974', "email": 'bavya4@example.com' },
    { "name": 'Gandi Devi', "studentId": '12206041', "email": 'bavya5@example.com' },
    { "name": 'Varshini', "studentId": '12210655', "email": 'bavya7@example.com' },
    { "name": 'Sahil', "studentId": '12212269', "email": 'bavya8@example.com' },
    { "name": 'Sabeer', "studentId": '12322992', "email": 'bavya9@example.com' },
    { "name": 'Manas', "studentId": '12223315', "email": 'bavya10@example.com' },
    { "name": 'chaithanya', "studentId": '12201710', "email": 'bavya11@example.com' },
    { "name": 'Ashish Kumar', "studentId": '12219412', "email": 'bavya12@example.com' }
]

async def seed():
    await init_db()
    print("Database connected. Seeding students...")
    
    for s in students:
        # Use studentId as the unique username/id for the system
        username = s["studentId"]
        existing = await User.find_one(User.username == username)
        if not existing:
            new_student = User(
                username=username,
                hashed_password=get_password_hash("password123"), # Default password
                role="student",
                full_name=s["name"]
            )
            await new_student.insert()
            print(f"Added: {s['name']} ({username})")
        else:
            print(f"Skipped (exists): {s['name']}")

    print("Seeding complete!")

if __name__ == "__main__":
    asyncio.run(seed())
