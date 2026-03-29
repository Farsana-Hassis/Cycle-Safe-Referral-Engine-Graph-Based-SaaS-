from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.fraud_flag import FraudFlag

router = APIRouter(prefix="/fraud", tags=["fraud"])

@router.get("/flags")
async def get_flags(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(FraudFlag).order_by(FraudFlag.created_at.desc()).limit(100))
    flags = result.scalars().all()
    # Replace internal user mappings with logic...
    output = []
    for f in flags:
        output.append({
            "uuid": str(f.uuid),
            "reason": f.reason,
            "detail": f.detail,
            "timestamp": f.created_at
        })
    return output
