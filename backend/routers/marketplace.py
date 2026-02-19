"""
Marketplace API Router
Browse, buy, and sell AI characters.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID

from database import get_db
from models_db import User, Character, MarketplaceListing, Purchase
from auth.dependencies import get_current_user, get_current_user_optional

router = APIRouter(prefix="/api/marketplace", tags=["marketplace"])


# =============================================================================
# Schemas
# =============================================================================

class ListingCreate(BaseModel):
    character_id: str
    title: str
    description: str = ""
    price_usdt: float = 0  # 0 = free


class ListingResponse(BaseModel):
    id: str
    title: str
    description: str
    preview_images: List[str]
    price_usdt: float
    downloads: int
    seller_id: str
    character_name: str
    character_appearance: str
    is_owned: bool = False

    class Config:
        from_attributes = True


# =============================================================================
# Endpoints  
# =============================================================================

@router.get("", response_model=List[ListingResponse])
async def list_marketplace(
    skip: int = 0,
    limit: int = 20,
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db)
):
    """Browse marketplace listings."""
    result = await db.execute(
        select(MarketplaceListing)
        .where(MarketplaceListing.is_active == True)
        .order_by(MarketplaceListing.downloads.desc())
        .offset(skip)
        .limit(limit)
    )
    listings = result.scalars().all()
    
    # Check which ones user already owns
    owned_ids = set()
    if user:
        purchases = await db.execute(
            select(Purchase.listing_id).where(Purchase.buyer_id == user.id)
        )
        owned_ids = {str(p) for p in purchases.scalars().all()}
    
    return [await _to_response(db, l, str(l.id) in owned_ids) for l in listings]


@router.get("/{listing_id}", response_model=ListingResponse)
async def get_listing(
    listing_id: UUID,
    user: Optional[User] = Depends(get_current_user_optional),
    db: AsyncSession = Depends(get_db)
):
    """Get listing details."""
    result = await db.execute(
        select(MarketplaceListing).where(MarketplaceListing.id == listing_id)
    )
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    is_owned = False
    if user:
        purchase = await db.execute(
            select(Purchase)
            .where(Purchase.listing_id == listing_id)
            .where(Purchase.buyer_id == user.id)
        )
        is_owned = purchase.scalar_one_or_none() is not None
    
    return await _to_response(db, listing, is_owned)


@router.post("", response_model=ListingResponse)
async def create_listing(
    data: ListingCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List character on marketplace."""
    # Verify character ownership
    result = await db.execute(
        select(Character)
        .where(Character.id == UUID(data.character_id))
        .where(Character.user_id == user.id)
    )
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    
    # Check if already listed
    existing = await db.execute(
        select(MarketplaceListing).where(MarketplaceListing.character_id == character.id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Character already listed")
    
    listing = MarketplaceListing(
        character_id=character.id,
        seller_id=user.id,
        title=data.title,
        description=data.description,
        preview_images=character.reference_images or [],
        price_usdt=data.price_usdt
    )
    db.add(listing)
    
    # Mark character as public
    character.is_public = True
    
    await db.commit()
    await db.refresh(listing)
    
    return await _to_response(db, listing, False)


@router.post("/{listing_id}/purchase")
async def purchase_listing(
    listing_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Purchase/download a listing."""
    # Get listing
    result = await db.execute(
        select(MarketplaceListing).where(MarketplaceListing.id == listing_id)
    )
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    # Check if already purchased
    existing = await db.execute(
        select(Purchase)
        .where(Purchase.listing_id == listing_id)
        .where(Purchase.buyer_id == user.id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already purchased")
    
    # For now: only allow free purchases (paid = TODO with payment verification)
    if listing.price_usdt > 0:
        raise HTTPException(status_code=402, detail="Paid purchases require payment verification")
    
    # Create purchase
    purchase = Purchase(
        listing_id=listing.id,
        buyer_id=user.id
    )
    db.add(purchase)
    
    # Increment downloads
    listing.downloads += 1
    
    # Clone character to buyer
    original = await db.execute(
        select(Character).where(Character.id == listing.character_id)
    )
    original_char = original.scalar_one()
    
    cloned = Character(
        user_id=user.id,
        name=f"{original_char.name} (from marketplace)",
        appearance=original_char.appearance,
        style_preset=original_char.style_preset,
        negative_prompt=original_char.negative_prompt,
        reference_images=original_char.reference_images
    )
    db.add(cloned)
    
    await db.commit()
    
    return {
        "status": "purchased",
        "character_id": str(cloned.id)
    }


@router.delete("/{listing_id}")
async def delete_listing(
    listing_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Remove listing from marketplace."""
    result = await db.execute(
        select(MarketplaceListing)
        .where(MarketplaceListing.id == listing_id)
        .where(MarketplaceListing.seller_id == user.id)
    )
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    listing.is_active = False
    await db.commit()
    
    return {"status": "deleted"}


# =============================================================================
# Helpers
# =============================================================================

async def _to_response(db: AsyncSession, listing: MarketplaceListing, is_owned: bool) -> ListingResponse:
    # Get character info
    result = await db.execute(
        select(Character).where(Character.id == listing.character_id)
    )
    character = result.scalar_one()
    
    return ListingResponse(
        id=str(listing.id),
        title=listing.title,
        description=listing.description,
        preview_images=listing.preview_images or [],
        price_usdt=listing.price_usdt,
        downloads=listing.downloads,
        seller_id=str(listing.seller_id),
        character_name=character.name,
        character_appearance=character.appearance[:200] + "..." if len(character.appearance) > 200 else character.appearance,
        is_owned=is_owned
    )
