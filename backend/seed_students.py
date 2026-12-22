import asyncio
from core.database import init_db
from models.models import User
from core.security import get_password_hash

students = [
    { "name": 'Student 1', "studentId": '10000001', "email": 'student1@example.com' },
    { "name": 'Student 2', "studentId": '10000002', "email": 'student2@example.com' },
    { "name": 'Student 3', "studentId": '10000003', "email": 'student3@example.com' },
    { "name": 'Student 4', "studentId": '10000004', "email": 'student4@example.com' },
    { "name": 'Student 5', "studentId": '10000005', "email": 'student5@example.com' },
    { "name": 'Student 6', "studentId": '10000006', "email": 'student6@example.com' },
    { "name": 'Student 7', "studentId": '10000007', "email": 'student7@example.com' },
    { "name": 'Student 8', "studentId": '10000008', "email": 'student8@example.com' },
    { "name": 'Student 9', "studentId": '10000009', "email": 'student9@example.com' },
    { "name": 'Student 10', "studentId": '10000010', "email": 'student10@example.com' },
    { "name": 'Student 11', "studentId": '10000011', "email": 'student11@example.com' },
    { "name": 'Student 12', "studentId": '10000012', "email": 'student12@example.com' },
    { "name": 'Student 13', "studentId": '10000013', "email": 'student13@example.com' },
    { "name": 'Student 14', "studentId": '10000014', "email": 'student14@example.com' },
    { "name": 'Student 15', "studentId": '10000015', "email": 'student15@example.com' },
    { "name": 'Student 16', "studentId": '10000016', "email": 'student16@example.com' },
    { "name": 'Student 17', "studentId": '10000017', "email": 'student17@example.com' },
    { "name": 'Student 18', "studentId": '10000018', "email": 'student18@example.com' },
    { "name": 'Student 19', "studentId": '10000019', "email": 'student19@example.com' },
    { "name": 'Student 20', "studentId": '10000020', "email": 'student20@example.com' }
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
