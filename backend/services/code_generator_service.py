import string
import random
from datetime import datetime
from models.models import Code


def generate_random_code(length=6) -> str:
    letters_and_digits = string.ascii_uppercase + string.digits
    return ''.join(random.choice(letters_and_digits) for i in range(length))


async def generate_and_store_code(slot_id: str) -> Code:
    new_code = Code(
        slot_id=slot_id,
        code=generate_random_code(),
        timestamp=datetime.utcnow()
    )
    await new_code.insert()
    return new_code


async def get_latest_code(slot_id: str) -> Code | None:
    codes = await Code.find(Code.slot_id == slot_id).sort("-timestamp").limit(1).to_list()
    if codes:
        return codes[0]
    return None
