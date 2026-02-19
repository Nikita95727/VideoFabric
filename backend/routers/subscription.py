"""
Subscription Router
Endpoints for managing user subscription and usage limits.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from models_db import User, SubscriptionTier
from database import get_db
from auth.dependencies import get_current_user
from services.subscription import SubscriptionService

router = APIRouter(prefix="/api/subscription", tags=["subscription"])

@router.get("/status")
async def get_subscription_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current usage and limits."""
    service = SubscriptionService(db)
    return service.get_user_limits(user)

@router.post("/upgrade")
async def upgrade_subscription(
    tier: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upgrade subscription tier.
    NOTE: This is a mock endpoint for development. 
    In production, this would be a webhook from a payment provider or crypto listener.
    """
    service = SubscriptionService(db)
    
    # Simple validation
    valid_tiers = [t.value for t in SubscriptionTier if t != SubscriptionTier.STARTER]
    if tier not in valid_tiers:
        # Allow downgrading to STARTER too if needed
        if tier != SubscriptionTier.STARTER.value:
             raise HTTPException(400, f"Invalid tier. Choose from {valid_tiers}")

    updated_user = await service.upgrade_tier(user, tier)
    return {
        "status": "success", 
        "message": f"Upgraded to {tier}",
        "tier": updated_user.subscription_tier
    }
