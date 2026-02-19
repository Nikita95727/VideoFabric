"""
Early Access Router
Handles email submissions for the waitlist/exclusive offer.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from pydantic import BaseModel, EmailStr
from datetime import datetime

from database import get_db
from models_db import EarlyAccessUser

router = APIRouter(
    prefix="/api/early-access",
    tags=["early-access"]
)

class EarlyAccessRequest(BaseModel):
    email: EmailStr
    payment_claimed: bool = False

@router.post("/join", status_code=status.HTTP_201_CREATED)
async def join_early_access(
    request: EarlyAccessRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a user for early access/waitlist.
    """
    # Check if email exists
    result = await db.execute(
        select(EarlyAccessUser).where(EarlyAccessUser.email == request.email)
    )
    existing_user = result.scalars().first()
    
    if existing_user:
        # If exists, just update payment_claimed if true
        if request.payment_claimed and not existing_user.payment_claimed:
            existing_user.payment_claimed = True
            await db.commit()
        return {"message": "You are already on the list!"}
    
    # Create new entry
    new_user = EarlyAccessUser(
        email=request.email,
        payment_claimed=request.payment_claimed
    )
    
    db.add(new_user)
    await db.commit()
    
    return {"message": "Successfully joined the early access list!"}
