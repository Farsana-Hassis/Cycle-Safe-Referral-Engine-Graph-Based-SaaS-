from pydantic import BaseModel, EmailStr, UUID4

class ClaimRequest(BaseModel):
    name: str
    email: str
    referral_code: str

class ClaimResponse(BaseModel):
    uuid: UUID4
    referral_code: str
    message: str
