import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from core.config import settings


async def clean_duplicates():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    db = client[settings.DATABASE_NAME]
    polls = db["polls"]

    # Find all groups with more than 1 record for same (student_id, slot_id, code)
    pipeline = [
        {"$group": {
            "_id": {"student_id": "$student_id", "slot_id": "$slot_id", "code": "$code"},
            "count": {"$sum": 1},
            "ids": {"$push": "$_id"},
            "first": {"$first": "$_id"}
        }},
        {"$match": {"count": {"$gt": 1}}}
    ]

    cursor = polls.aggregate(pipeline)
    deleted_total = 0

    async for group in cursor:
        # Keep only the first record, delete the rest
        ids_to_delete = [i for i in group["ids"] if i != group["first"]]
        result = await polls.delete_many({"_id": {"$in": ids_to_delete}})
        deleted_total += result.deleted_count
        print(f"Cleaned: student={group['_id']['student_id']} code={group['_id']['code']} — removed {result.deleted_count}")

    print(f"\nDone. Total duplicate polls removed: {deleted_total}")
    client.close()


if __name__ == "__main__":
    asyncio.run(clean_duplicates())
