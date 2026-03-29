from sqlalchemy import BigInteger, Column, Numeric, Integer, ForeignKey, func, DateTime
from sqlalchemy.dialects.postgresql import UUID
import uuid as uuid_module
from app.database import Base

class Reward(Base):
    __tablename__ = "rewards"

    id          = Column(BigInteger, primary_key=True, autoincrement=True)
    uuid        = Column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid_module.uuid4)
    user_id     = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    referral_id = Column(BigInteger, ForeignKey("referrals.id"), nullable=False)
    amount      = Column(Numeric(10, 2), nullable=False)
    depth_level = Column(Integer, nullable=False)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())
