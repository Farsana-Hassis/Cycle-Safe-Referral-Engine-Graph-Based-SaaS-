from app.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.config import settings
from sqlalchemy import select
from app.models.user import User
from app.models.reward import Reward
from app.models.activity_log import ActivityLog
import asyncio

async def _distribute_rewards(new_user_int_id: int, referral_int_id: int):
    async with AsyncSessionLocal() as session:
        # Get new user
        result = await session.execute(select(User).where(User.id == new_user_int_id))
        new_user = result.scalars().first()
        if not new_user:
            return
            
        current_id = new_user.referred_by
        depth = 1
        
        rewards = {
            1: settings.reward_level_1,
            2: settings.reward_level_2,
            3: settings.reward_level_3
        }

        while current_id is not None and depth <= settings.reward_depth:
            amount = rewards.get(depth, 0.0)
            
            # Grant reward
            reward_record = Reward(user_id=current_id, referral_id=referral_int_id, amount=amount, depth_level=depth)
            session.add(reward_record)
            
            # Fetch user to update balance and get parent
            res = await session.execute(select(User).where(User.id == current_id))
            referrer = res.scalars().first()
            if referrer:
                referrer.reward_balance = float(referrer.reward_balance) + amount
                
                # Activity log
                log = ActivityLog(event="reward_distributed", actor_id=current_id, detail=f"Received {amount} at depth {depth}")
                session.add(log)
                
                current_id = referrer.referred_by
            else:
                current_id = None
                
            depth += 1
            
        # Log referral completed
        log_completed = ActivityLog(event="referral_completed", actor_id=new_user_int_id, detail=f"Enrolled successfully")
        session.add(log_completed)
        
        await session.commit()

@celery_app.task(name="distribute_rewards")
def distribute_rewards(new_user_int_id: int, referral_int_id: int):
    # Wrap asyncio in celery synchronous context
    asyncio.run(_distribute_rewards(new_user_int_id, referral_int_id))
