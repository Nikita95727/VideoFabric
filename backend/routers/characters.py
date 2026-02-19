"""
Characters API Router
CRUD for AI models (characters) that users create and manage.
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
import shutil
from pathlib import Path

from database import get_db
from models_db import User, Character
from auth.dependencies import get_current_user
from config import get_settings

settings = get_settings()
router = APIRouter(prefix="/api/characters", tags=["characters"])


# =============================================================================
# Schemas
# =============================================================================

class CharacterCreate(BaseModel):
    name: str
    appearance: str  # Physical description injected into prompts
    style_preset: dict = {}  # {art_style, lighting, mood}
    negative_prompt: str = ""


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    appearance: Optional[str] = None
    style_preset: Optional[dict] = None
    negative_prompt: Optional[str] = None
    is_public: Optional[bool] = None


class CharacterResponse(BaseModel):
    id: str
    name: str
    appearance: str
    style_preset: dict
    negative_prompt: str
    reference_images: List[str]
    is_public: bool
    created_at: str

    class Config:
        from_attributes = True


# =============================================================================
# Endpoints
# =============================================================================

@router.post("", response_model=CharacterResponse)
async def create_character(
    data: CharacterCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new AI model (character)."""
    # Check limits
    from services.subscription import SubscriptionService
    subscription_service = SubscriptionService(db)
    
    # Get current count
    result = await db.execute(
        select(Character).where(Character.user_id == user.id)
    )
    current_count = len(result.scalars().all())
    
    await subscription_service.check_character_limit(user, current_count)

    character = Character(
        user_id=user.id,
        name=data.name,
        appearance=data.appearance,
        style_preset=data.style_preset,
        negative_prompt=data.negative_prompt
    )
    db.add(character)
    await db.commit()
    await db.refresh(character)
    
    return _to_response(character)


@router.get("", response_model=List[CharacterResponse])
async def list_characters(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List all user's characters."""
    result = await db.execute(
        select(Character)
        .where(Character.user_id == user.id)
        .order_by(Character.created_at.desc())
    )
    return [_to_response(c) for c in result.scalars().all()]


@router.get("/{character_id}", response_model=CharacterResponse)
async def get_character(
    character_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get character by ID."""
    character = await _get_user_character(db, user.id, character_id)
    return _to_response(character)


@router.put("/{character_id}", response_model=CharacterResponse)
async def update_character(
    character_id: UUID,
    data: CharacterUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update character."""
    character = await _get_user_character(db, user.id, character_id)
    
    if data.name is not None:
        character.name = data.name
    if data.appearance is not None:
        character.appearance = data.appearance
    if data.style_preset is not None:
        character.style_preset = data.style_preset
    if data.negative_prompt is not None:
        character.negative_prompt = data.negative_prompt
    if data.is_public is not None:
        character.is_public = data.is_public
    
    await db.commit()
    await db.refresh(character)
    return _to_response(character)


@router.delete("/{character_id}")
async def delete_character(
    character_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete character."""
    character = await _get_user_character(db, user.id, character_id)
    await db.delete(character)
    await db.commit()
    return {"status": "deleted"}


@router.post("/{character_id}/reference")
async def upload_reference_image(
    character_id: UUID,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Upload reference image for character consistency."""
    character = await _get_user_character(db, user.id, character_id)
    
    # Save file
    upload_dir = settings.uploads_dir / str(user.id) / str(character_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = upload_dir / file.filename
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    
    # Add to character
    if character.reference_images is None:
        character.reference_images = []
    character.reference_images = character.reference_images + [str(file_path)]
    
    await db.commit()
    return {"path": str(file_path)}


# =============================================================================
# Helpers
# =============================================================================

async def _get_user_character(db: AsyncSession, user_id: UUID, character_id: UUID) -> Character:
    result = await db.execute(
        select(Character)
        .where(Character.id == character_id)
        .where(Character.user_id == user_id)
    )
    character = result.scalar_one_or_none()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return character


def _to_response(character: Character) -> CharacterResponse:
    return CharacterResponse(
        id=str(character.id),
        name=character.name,
        appearance=character.appearance,
        style_preset=character.style_preset or {},
        negative_prompt=character.negative_prompt or "",
        reference_images=character.reference_images or [],
        is_public=character.is_public,
        created_at=character.created_at.isoformat()
    )
