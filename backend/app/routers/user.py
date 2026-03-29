from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select
from app.database import get_db
from app.models.user import User

router = APIRouter(prefix="/user", tags=["user"])

@router.get("/{uuid}/graph")
async def get_graph(uuid: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.uuid == uuid))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    query = text("""
        WITH RECURSIVE tree AS (
            SELECT id, uuid, name, referral_code, referred_by, 1 as depth
            FROM users WHERE id = :user_id
            UNION ALL
            SELECT u.id, u.uuid, u.name, u.referral_code, u.referred_by, t.depth + 1
            FROM users u
            JOIN tree t ON u.referred_by = t.id
            WHERE t.depth < 5
        )
        SELECT * FROM tree;
    """)
    res = await db.execute(query, {"user_id": user.id})
    nodes = res.fetchall()
    
    # build tree manually from simple flat query results
    nodes_map = {}
    for row in nodes:
        nodes_map[row.id] = {
            "id": row.id,
            "uuid": str(row.uuid),
            "name": row.name,
            "referral_code": row.referral_code,
            "referred_by": row.referred_by,
            "children": []
        }
    
    root = None
    for n_id, data in nodes_map.items():
        # Clean 'id' and 'referred_by' to hide BIGSERIAl locally
        parent_id = data["referred_by"]
        if parent_id in nodes_map and n_id != user.id:
            nodes_map[parent_id]["children"].append(data)
        elif n_id == user.id:
            root = data
            
    # Cleanup tree to only expose safe properties
    def clean(node):
        del node["id"]
        del node["referred_by"]
        for child in node["children"]:
            clean(child)
    if root:
        clean(root)
    
    return root

@router.get("/{uuid}/rewards")
async def get_rewards(uuid: str, db: AsyncSession = Depends(get_db)):
    # To implement
    return {"status": "ok"}
