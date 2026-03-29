from sqlalchemy import BigInteger, Column, Text, ForeignKey, func, DateTime
from sqlalchemy.dialects.postgresql import UUID
import uuid as uuid_module
from app.database import Base

class FraudFlag(Base):
    __tablename__ = "fraud_flags"

    id                    = Column(BigInteger, primary_key=True, autoincrement=True)
    uuid                  = Column(UUID(as_uuid=True), unique=True, nullable=False, default=uuid_module.uuid4)
    user_id               = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    attempted_referrer_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    reason                = Column(Text, nullable=False)
    detail                = Column(Text)
    created_at            = Column(DateTime(timezone=True), server_default=func.now())
