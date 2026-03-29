from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.redis_client import redis_client
from app.config import settings

async def run_fraud_checks(session: AsyncSession, referrer: User, new_email: str):
    # 1. Duplicate email
    result = await session.execute(select(User).where(User.email == new_email))
    if result.scalars().first():
        return "duplicate"

    # 2. Self-referral
    if referrer.email == new_email:
        return "self_referral"

    # 3. Velocity limit
    redis_key = f"velocity:{referrer.id}"
    count = await redis_client.get(redis_key)
    if count and int(count) >= settings.velocity_limit:
        return "velocity"
    
    # Increment and set TTL
    pipe = redis_client.pipeline()
    pipe.incr(redis_key)
    if not count:
        pipe.expire(redis_key, 60)
    await pipe.execute()
    
    return None
