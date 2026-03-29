from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, func
from app.database import get_db
from app.schemas.dashboard import DashboardMetrics
from app.models.user import User
from app.models.referral import Referral
from app.models.fraud_flag import FraudFlag
from app.models.reward import Reward

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/metrics", response_model=DashboardMetrics)
async def get_metrics(db: AsyncSession = Depends(get_db)):
    users_count = await db.scalar(select(func.count(User.id)))
    referrals_count = await db.scalar(select(func.count(Referral.id)))
    valid_count = await db.scalar(select(func.count(Referral.id)).where(Referral.status == 'valid'))
    rejected_count = await db.scalar(select(func.count(Referral.id)).where(Referral.status == 'rejected'))
    fraud_count = await db.scalar(select(func.count(FraudFlag.id)))
    rewards_total = await db.scalar(select(func.coalesce(func.sum(Reward.amount), 0)))
    
    return DashboardMetrics(
        total_users=users_count or 0,
        total_referrals=referrals_count or 0,
        valid_referrals=valid_count or 0,
        rejected_referrals=rejected_count or 0,
        fraud_attempts=fraud_count or 0,
        total_rewards_distributed=float(rewards_total or 0)
    )
