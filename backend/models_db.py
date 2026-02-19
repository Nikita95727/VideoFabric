"""
Database Models
SQLAlchemy ORM models for VideoFabric platform.
"""
import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Float, 
    DateTime, ForeignKey, JSON, ARRAY, Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from database import Base


class SubscriptionTier(str, enum.Enum):
    STARTER = "starter"
    CREATOR = "creator"
    AGENCY = "agency"


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"


class JobStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


# =============================================================================
# User Model
# =============================================================================

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=True)
    wallet_address = Column(String(42), unique=True, nullable=True)  # ETH wallet
    
    # Subscription
    subscription_tier = Column(
        SQLEnum(SubscriptionTier), 
        default=SubscriptionTier.STARTER
    )
    subscription_expires_at = Column(DateTime, nullable=True)
    
    # Usage tracking
    generations_this_month = Column(Integer, default=0)
    generations_reset_at = Column(DateTime, default=datetime.utcnow)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    characters = relationship("Character", back_populates="user", cascade="all, delete-orphan")
    generations = relationship("Generation", back_populates="user", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="user", cascade="all, delete-orphan")
    listings = relationship("MarketplaceListing", back_populates="seller", foreign_keys="MarketplaceListing.seller_id")
    purchases = relationship("Purchase", back_populates="buyer")


# =============================================================================
# Character Model (AI Model)
# =============================================================================

class Character(Base):
    __tablename__ = "characters"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Identity
    name = Column(String(100), nullable=False)
    
    # Appearance - injected into every prompt
    appearance = Column(Text, nullable=False)  # "young woman with long black hair..."
    
    # Style settings
    style_preset = Column(JSON, default={})  # {art_style, lighting, mood, suffix}
    negative_prompt = Column(Text, default="")  # Things to avoid
    
    # Reference images for visual consistency
    reference_images = Column(ARRAY(Text), default=[])
    
    # Future: trained LoRA model
    lora_model_path = Column(String(255), nullable=True)
    
    # Marketplace
    is_public = Column(Boolean, default=False)  # Available on marketplace
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="characters")
    generations = relationship("Generation", back_populates="character")
    listing = relationship("MarketplaceListing", back_populates="character", uselist=False)


# =============================================================================
# Generation Model
# =============================================================================

class Generation(Base):
    __tablename__ = "generations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    character_id = Column(UUID(as_uuid=True), ForeignKey("characters.id"), nullable=True)
    
    # Generation details
    job_type = Column(String(20))  # text_to_video, image_to_video
    user_prompt = Column(Text)  # What user typed
    final_prompt = Column(Text)  # Character appearance + user prompt
    parameters = Column(JSON, default={})  # width, height, fps, etc.
    
    # Results
    video_url = Column(String(255), nullable=True)
    thumbnail_url = Column(String(255), nullable=True)
    status = Column(SQLEnum(JobStatus), default=JobStatus.PENDING)
    error = Column(Text, nullable=True)
    
    # Publishing status
    published_to = Column(JSON, default=[])  # [{platform, post_id, published_at}]
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="generations")
    character = relationship("Character", back_populates="generations")


# =============================================================================
# Payment Model
# =============================================================================

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Transaction details
    tx_hash = Column(String(66), unique=True, nullable=False)
    network = Column(String(20))  # ethereum, bsc, polygon
    token = Column(String(10))  # USDT, USDC
    amount = Column(Float)
    
    # Subscription
    plan = Column(String(20))  # creator, pro
    
    # Status
    status = Column(SQLEnum(PaymentStatus), default=PaymentStatus.PENDING)
    confirmed_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="payments")


# =============================================================================
# Marketplace Models
# =============================================================================

class MarketplaceListing(Base):
    __tablename__ = "marketplace_listings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    character_id = Column(UUID(as_uuid=True), ForeignKey("characters.id"), nullable=False)
    seller_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Listing details
    title = Column(String(200), nullable=False)
    description = Column(Text, default="")
    preview_images = Column(ARRAY(Text), default=[])
    
    # Pricing
    price_usdt = Column(Float, default=0)  # 0 = free
    
    # Stats
    downloads = Column(Integer, default=0)
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    character = relationship("Character", back_populates="listing")
    seller = relationship("User", back_populates="listings", foreign_keys=[seller_id])
    purchases = relationship("Purchase", back_populates="listing")


class Purchase(Base):
    __tablename__ = "purchases"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id = Column(UUID(as_uuid=True), ForeignKey("marketplace_listings.id"), nullable=False)
    buyer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    payment_id = Column(UUID(as_uuid=True), ForeignKey("payments.id"), nullable=True)  # null if free
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    listing = relationship("MarketplaceListing", back_populates="purchases")
    buyer = relationship("User", back_populates="purchases")


# =============================================================================
# Early Access Model
# =============================================================================

class EarlyAccessUser(Base):
    __tablename__ = "early_access_users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False)
    
    # Optional: track if they claimed they paid
    payment_claimed = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)

