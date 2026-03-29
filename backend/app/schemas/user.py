from pydantic import BaseModel, UUID4
from datetime import datetime
from typing import Optional

class UserResponse(BaseModel):
    uuid: UUID4
    email: str
    name: str
    referral_code: str
    reward_balance: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
