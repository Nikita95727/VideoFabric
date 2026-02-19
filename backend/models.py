"""
VideoFabric Pydantic Models
Request/Response schemas for the API.
"""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
from uuid import UUID, uuid4


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobType(str, Enum):
    TEXT_TO_IMAGE = "text_to_image"
    TEXT_TO_VIDEO = "text_to_video"
    IMAGE_TO_VIDEO = "image_to_video"


# === Request Models ===

class TextToImageRequest(BaseModel):
    """Request for text-to-image generation."""
    prompt: str = Field(..., min_length=1, max_length=2000, description="Text prompt for generation")
    negative_prompt: str = Field(default="blurry, low quality, distorted", description="Negative prompt")
    width: int = Field(default=1024, ge=512, le=1536, description="Image width")
    height: int = Field(default=1024, ge=512, le=1536, description="Image height")
    guidance_scale: float = Field(default=7.5, ge=1.0, le=20.0, description="CFG scale")
    num_inference_steps: int = Field(default=30, ge=10, le=100, description="Diffusion steps")
    seed: Optional[int] = Field(default=None, description="Random seed for reproducibility")


class TextToVideoRequest(BaseModel):
    """Request for text-to-video generation."""
    prompt: str = Field(..., min_length=1, max_length=2000, description="Text prompt for generation")
    negative_prompt: str = Field(default="blurry, low quality, distorted", description="Negative prompt")
    width: int = Field(default=1024, ge=512, le=1536, description="Image width")
    height: int = Field(default=1024, ge=512, le=1536, description="Image height")
    num_frames: int = Field(default=25, ge=14, le=50, description="Number of video frames")
    fps: int = Field(default=6, ge=4, le=30, description="Video FPS")
    guidance_scale: float = Field(default=7.5, ge=1.0, le=20.0, description="CFG scale")
    num_inference_steps: int = Field(default=30, ge=10, le=100, description="Diffusion steps")
    seed: Optional[int] = Field(default=None, description="Random seed for reproducibility")


class ImageToVideoRequest(BaseModel):
    """Request for image-to-video generation."""
    prompt: str = Field(default="", max_length=2000, description="Optional motion prompt")
    num_frames: int = Field(default=25, ge=14, le=50, description="Number of video frames")
    fps: int = Field(default=6, ge=4, le=30, description="Video FPS")
    motion_bucket_id: int = Field(default=127, ge=1, le=255, description="Motion intensity")
    noise_aug_strength: float = Field(default=0.02, ge=0.0, le=1.0, description="Noise augmentation")
    decode_chunk_size: int = Field(default=8, ge=1, le=25, description="VAE decode chunk size")
    seed: Optional[int] = Field(default=None, description="Random seed")


# === Response Models ===

class JobResponse(BaseModel):
    """Response for job creation."""
    job_id: UUID = Field(default_factory=uuid4)
    status: JobStatus = JobStatus.PENDING
    job_type: JobType
    created_at: datetime = Field(default_factory=datetime.utcnow)
    message: str = "Job queued successfully"


class JobStatusResponse(BaseModel):
    """Response for job status query."""
    job_id: UUID
    status: JobStatus
    job_type: JobType
    progress: float = Field(default=0.0, ge=0.0, le=100.0)
    prompt: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    error: Optional[str] = None


class GalleryItem(BaseModel):
    """Single gallery item."""
    job_id: UUID
    job_type: JobType
    prompt: str
    video_url: Optional[str] = None
    image_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    creator_name: Optional[str] = None
    created_at: datetime
    duration_seconds: Optional[float] = None


class GalleryResponse(BaseModel):
    """Response for gallery listing."""
    items: list[GalleryItem]
    total: int
    page: int
    per_page: int


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str = "1.0.0"
    redis_connected: bool = False
    models_loaded: dict[str, bool] = {}
