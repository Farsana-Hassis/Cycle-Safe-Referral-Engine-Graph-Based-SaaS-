import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.database import Base, DATABASE_URL
from app.models.user import User
from app.models.fraud_flag import FraudFlag
from app.redis_client import redis_client
import string, secrets

def generate_code():
    chars = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(chars) for _ in range(8))

async def main():
    engine = create_async_engine(DATABASE_URL, echo=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
        
    SessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with SessionLocal() as session:
        # 1 root user
        alice = User(name="Alice", email="alice@example.com", referral_code=generate_code())
        session.add(alice)
        await session.commit()
        await session.refresh(alice)
        
        # 3 children of Alice
        children = []
        for i in range(3):
            child = User(name=f"Child {i}", email=f"child{i}@example.com", referral_code=generate_code(), referred_by=alice.id)
            session.add(child)
            children.append(child)
        await session.commit()
        
        # Populate Redis for children
        for c in children:
            await session.refresh(c)
            await redis_client.sadd(f"ancestors:{c.id}", str(alice.id))
            
        grand_children = []
        for child in children:
            for j in range(2):
                gc = User(name=f"Grandchild {child.id}_{j}", email=f"gc_{child.id}_{j}@example.com", referred_by=child.id, referral_code=generate_code())
                session.add(gc)
                grand_children.append((child, gc))
        await session.commit()
        
        for parent, gc in grand_children:
            await session.refresh(gc)
            parent_ancestors = await redis_client.smembers(f"ancestors:{parent.id}")
            anc = set(parent_ancestors)
            anc.add(str(parent.id))
            if anc:
                await redis_client.sadd(f"ancestors:{gc.id}", *list(anc))
            
        gg_children = []
        for parent, gc in grand_children:
            ggc = User(name=f"GGC_{gc.id}", email=f"ggc_{gc.id}@example.com", referred_by=gc.id, referral_code=generate_code())
            session.add(ggc)
            gg_children.append((gc, ggc))
        
        await session.commit()
        
        for parent, ggc in gg_children:
            await session.refresh(ggc)
            parent_ancestors = await redis_client.smembers(f"ancestors:{parent.id}")
            anc = set(parent_ancestors)
            anc.add(str(parent.id))
            if anc:
                await redis_client.sadd(f"ancestors:{ggc.id}", *list(anc))
            
        # Fraud flags
        f1 = FraudFlag(reason="cycle", attempted_referrer_id=alice.id, detail="Cycle attempt recorded")
        f2 = FraudFlag(reason="self_referral", detail="Self-referral check")
        f3 = FraudFlag(reason="velocity", detail="Velocity exceeded limit")
        session.add_all([f1, f2, f3])
        await session.commit()
        
        print("Done seeding initial tree structure.")

if __name__ == "__main__":
    asyncio.run(main())
