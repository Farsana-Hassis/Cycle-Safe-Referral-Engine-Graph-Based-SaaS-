from sqlalchemy import BigInteger, Column, Text, ForeignKey, func, DateTime
from sqlalchemy.dialects.postgresql import UUID
import uuid as uuid_module
from app.database import Base

class Referral(Base):
    __tablename__ = "referrals"

    id          = Column(BigInteger, primary_key=True, autoincrement=True)
    uuid        = Column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid_module.uuid4)
    child_id    = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    parent_id   = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    status      = Column(Text, default="valid")
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
