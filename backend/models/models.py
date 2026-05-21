from beanie import Document, Indexed
from pymongo import IndexModel, ASCENDING
from pydantic import Field
from typing import Optional
from datetime import datetime


class User(Document):
    username: str
    hashed_password: str
    role: str  # "student" | "teacher"
    full_name: Optional[str] = None

    class Settings:
        name = "users"


class Slot(Document):
    title: str = "Duty Leave Session"
    room: str = "General"
    start_time: datetime
    end_time: datetime
    frequency: int  # polling interval in minutes (1-15)

    min_poll_ratio: float  # e.g. 0.8 for 80% attendance required
    is_active: bool = False

    class Settings:
        name = "slots"


class Device(Document):
    device_id: str
    room: str
    is_online: bool = False

    class Settings:
        name = "devices"


class Code(Document):
    slot_id: str
    code: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "codes"


class Poll(Document):
    student_id: str
    slot_id: str
    code: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        name = "polls"
        # Unique compound index: one submission per student per code per slot
        # This blocks duplicates at the DB level even under race conditions
        indexes = [
            IndexModel(
                [("student_id", ASCENDING), ("slot_id", ASCENDING), ("code", ASCENDING)],
                unique=True,
                name="unique_student_slot_code"
            )
        ]


class Attendance(Document):
    student_id: str
    slot_id: str
    poll_count: int
    status: str  # "PASS" | "FAIL"

    class Settings:
        name = "attendance"
