"""
Subscription Service
Handles subscription limits, credit usage tracking, and tier validation.
"""
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException

from models_db import User, SubscriptionTier
from config import get_settings

settings = get_settings()

class SubscriptionService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def check_generation_limit(self, user: User) -> bool:
        """
        Check if user has sufficient credits for generation.
        Raises HTTPException if limit reached.
        """
        limits = settings.tier_limits.get(user.subscription_tier.value)
        if not limits:
            # Fallback to starter if tier unknown
            limits = settings.tier_limits["starter"]
            
        # Check monthly reset
        now = datetime.utcnow()
        if user.generations_reset_at and now > user.generations_reset_at:
            user.generations_this_month = 0
            user.generations_reset_at = now + timedelta(days=30)
            await self.db.commit()
            
        if user.generations_this_month >= limits["credits"]:
            raise HTTPException(
                status_code=403, 
                detail=f"Monthly generation limit reached for {user.subscription_tier.value} tier. Upgrade to generate more."
            )
            
        return True

    async def increment_generation_count(self, user: User):
        """Increment usage count after successful generation."""
        user.generations_this_month += 1
        await self.db.commit()

    async def check_character_limit(self, user: User, current_count: int) -> bool:
        """
        Check if user can create more characters.
        Raises HTTPException if limit reached.
        """
        limits = settings.tier_limits.get(user.subscription_tier.value)
        if not limits:
             limits = settings.tier_limits["starter"]
             
        if current_count >= limits["characters"]:
             raise HTTPException(
                status_code=403, 
                detail=f"Character limit reached ({limits['characters']}) for {user.subscription_tier.value} tier. Upgrade to create more."
            )
        return True

    def get_user_limits(self, user: User) -> dict:
        """Get limits and current usage for the user."""
        limits = settings.tier_limits.get(user.subscription_tier.value, settings.tier_limits["starter"])
        
        return {
            "tier": user.subscription_tier.value,
            "credits_limit": limits["credits"],
            "credits_used": user.generations_this_month,
            "credits_remaining": max(0, limits["credits"] - user.generations_this_month),
            "character_limit": limits["characters"],
            "private_mode": limits["private"],
            "watermark": limits["watermark"],
            "reset_date": user.generations_reset_at.isoformat() if user.generations_reset_at else None
        }

    async def upgrade_tier(self, user: User, tier: str):
        """
        Upgrade user tier (Mock implementation until crypto payments).
        """
        if tier not in [t.value for t in SubscriptionTier]:
             raise HTTPException(status_code=400, detail="Invalid tier")
        
        user.subscription_tier = SubscriptionTier(tier)
        # Reset limits or carry over? Typically upgrades give fresh limits or prorated. 
        # For simplicity, we reset limits on upgrade.
        user.generations_this_month = 0
        user.generations_reset_at = datetime.utcnow() + timedelta(days=30)
        
        await self.db.commit()
        await self.db.refresh(user)
        return user
