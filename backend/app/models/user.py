from sqlalchemy import BigInteger, Column, Text, Numeric, ForeignKey, func, DateTime
from sqlalchemy.dialects.postgresql import UUID
import uuid as uuid_module
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id             = Column(BigInteger, primary_key=True, autoincrement=True)
    uuid           = Column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid_module.uuid4)
    email          = Column(Text, unique=True, nullable=False)
    name           = Column(Text, nullable=False)
    referral_code  = Column(Text, unique=True, nullable=False)
    referred_by    = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    reward_balance = Column(Numeric(12, 2), default=0)
    status         = Column(Text, default="active")
    created_at     = Column(DateTime(timezone=True), server_default=func.now())
