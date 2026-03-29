from sqlalchemy import BigInteger, Column, Text, ForeignKey, func, DateTime
from app.database import Base

class ActivityLog(Base):
    __tablename__ = "activity_log"

    id         = Column(BigInteger, primary_key=True, autoincrement=True)
    event      = Column(Text, nullable=False)
    actor_id   = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    detail     = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
