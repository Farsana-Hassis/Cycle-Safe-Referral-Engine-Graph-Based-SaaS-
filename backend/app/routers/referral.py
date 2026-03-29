from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.user import User
from app.models.referral import Referral
from app.models.fraud_flag import FraudFlag
from app.schemas.referral import ClaimRequest, ClaimResponse
from app.schemas.user import UserResponse
from app.services.fraud import run_fraud_checks
from app.services.cycle_detection import is_cycle
from app.redis_client import redis_client
import secrets
import string

# Need to import tasks but we can avoid circular by calling celery directly or importing carefully
from app.tasks.reward_tasks import distribute_rewards

router = APIRouter(prefix="/referral", tags=["referral"])

def generate_code() -> str:
    chars = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(chars) for _ in range(8))

@router.post("/claim", response_model=ClaimResponse)
async def claim_referral(request: ClaimRequest, db: AsyncSession = Depends(get_db)):
    # 1. Resolve referrer
    result = await db.execute(select(User).where(User.referral_code == request.referral_code))
    referrer = result.scalars().first()
    
    if not referrer:
        raise HTTPException(status_code=404, detail="Referral code not found")
        
    referrer_int_id = referrer.id
    
    # 2. Fraud checks
    fraud_reason = await run_fraud_checks(db, referrer, request.email)
    if fraud_reason:
        flag = FraudFlag(attempted_referrer_id=referrer_int_id, reason=fraud_reason, detail=f"{fraud_reason} triggered")
        db.add(flag)
        await db.commit()
        raise HTTPException(status_code=422, detail=f"Fraud detected: {fraud_reason}")

    # Generate unique referral code
    new_code = generate_code()
    
    # Add user to get ID for cycle check
    new_user = User(email=request.email, name=request.name, referral_code=new_code, referred_by=referrer_int_id)
    db.add(new_user)
    await db.flush()
    
    # 3. Cycle Detection
    cycle_detected = await is_cycle(db, referrer_int_id, new_user.id)
    
    if cycle_detected:
        new_user.referred_by = None
        flag = FraudFlag(user_id=new_user.id, attempted_referrer_id=referrer_int_id, reason="cycle")
        db.add(flag)
        await db.commit()
        raise HTTPException(status_code=422, detail="Cycle detected")
        
    # 5. Insert Referral row
    referral = Referral(child_id=new_user.id, parent_id=referrer_int_id)
    db.add(referral)
    await db.flush()
    
    # 6. Update Redis Ancestor set
    parent_key = f"ancestors:{referrer_int_id}"
    new_user_key = f"ancestors:{new_user.id}"
    
    # Get parent ancestors and add parent
    parent_ancestors = await redis_client.smembers(parent_key)
    new_ancestors = set(parent_ancestors)
    new_ancestors.add(str(referrer_int_id))
    
    if new_ancestors:
        await redis_client.sadd(new_user_key, *list(new_ancestors))
        await redis_client.expire(new_user_key, 86400)
    
    await db.commit()
    await db.refresh(new_user)
    await db.refresh(referral)
    
    # 7. Enqueue Celery Task
    distribute_rewards.delay(new_user.id, referral.id)
    
    return ClaimResponse(uuid=new_user.uuid, referral_code=new_user.referral_code, message="Referral claimed successfully")
