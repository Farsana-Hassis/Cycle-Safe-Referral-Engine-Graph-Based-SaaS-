from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.redis_client import redis_client

async def is_cycle(session: AsyncSession, referrer_int_id: int, new_user_int_id: int) -> bool:
    # 1. Acquire transaction lock (must be in transaction)
    await session.execute(text("SELECT pg_advisory_xact_lock(:id)"), {"id": referrer_int_id})

    # 2. Check Redis
    redis_key = f"ancestors:{referrer_int_id}"
    exists = await redis_client.exists(redis_key)
    if exists:
        return await redis_client.sismember(redis_key, str(new_user_int_id))

    # 3. PostgreSQL recursive CTE fallback
    query = text("""
        WITH RECURSIVE ancestors AS (
            SELECT referred_by FROM users WHERE id = :referrer_id
            UNION ALL
            SELECT u.referred_by FROM users u
            JOIN ancestors a ON u.id = a.referred_by
            WHERE a.referred_by IS NOT NULL
        )
        SELECT array_agg(referred_by) FROM ancestors;
    """)
    result = await session.execute(query, {"referrer_id": referrer_int_id})
    ancestors_array = result.scalar()

    ancestors = []
    if ancestors_array:
        ancestors = [str(a) for a in ancestors_array if a is not None]

    if ancestors:
        await redis_client.sadd(redis_key, *ancestors)
    
    await redis_client.expire(redis_key, 86400)

    # 4. Return True if cycle
    return new_user_int_id in (ancestors_array or [])
