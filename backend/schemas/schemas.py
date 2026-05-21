from pydantic import BaseModel, model_validator
from datetime import datetime
from typing import Any


class UserLogin(BaseModel):
    username: str
    password: str

    @model_validator(mode='before')
    @classmethod
    def normalize_username_field(cls, values: Any) -> Any:
        """Accept 'email', 'studentId', or 'student_id' as aliases for 'username'.
        This handles Android apps that send different field names."""
        if isinstance(values, dict) and 'username' not in values:
            for alt_key in ('email', 'studentId', 'student_id', 'user', 'id'):
                if alt_key in values:
                    values['username'] = values[alt_key]
                    break
        return values


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class SlotCreate(BaseModel):
    title: str = "Duty Leave Session"
    room: str = "General"
    start_time: datetime
    end_time: datetime
    frequency: int
    min_poll_ratio: float


class SlotResponse(BaseModel):
    id: str
    title: str
    room: str = "General"
    start_time: datetime
    end_time: datetime
    frequency: int
    min_poll_ratio: float
    is_active: bool


class PollSubmit(BaseModel):
    code: str


class DeviceRegister(BaseModel):
    device_id: str
    room: str
