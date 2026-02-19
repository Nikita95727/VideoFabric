"""
VideoFabric Configuration
Environment-based configuration for the backend services.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache

# Set HuggingFace cache to writable directory BEFORE any imports
HF_CACHE_DIR = str(Path(__file__).parent.parent / "models_cache")
os.environ["HF_HOME"] = HF_CACHE_DIR
os.environ["HUGGINGFACE_HUB_CACHE"] = HF_CACHE_DIR
os.environ["TRANSFORMERS_CACHE"] = HF_CACHE_DIR
os.environ["XDG_CACHE_HOME"] = HF_CACHE_DIR



class Settings(BaseSettings):
    # Application
    app_name: str = "VideoFabric"
    debug: bool = True
    secret_key: str = "change-me-in-production"
    
    # Database
    database_url: str = "postgresql+asyncpg://videofabric:videofabric_secret@localhost:5433/videofabric"
    
    # JWT Auth
    jwt_secret: str = "jwt-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    
    # Paths
    base_dir: Path = Path(__file__).parent.parent
    output_dir: Path = Path(__file__).parent.parent / "outputs"
    models_dir: Path = Path(__file__).parent.parent / "models"
    temp_dir: Path = Path(__file__).parent.parent / "temp"
    uploads_dir: Path = Path(__file__).parent.parent / "uploads"
    
    # Redis & Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    
    # AI Models
    flux_model: str = "black-forest-labs/FLUX.1-schnell"
    sdxl_model: str = "stabilityai/stable-diffusion-xl-base-1.0"
    sdxl_refiner: str = "stabilityai/stable-diffusion-xl-refiner-1.0"
    svd_model: str = "stabilityai/stable-video-diffusion-img2vid-xt"
    
    # Generation Settings
    default_image_width: int = 1024
    default_image_height: int = 1024
    default_video_frames: int = 25
    default_video_fps: int = 8  # Smoother playback
    
    # Hardware
    device: str = "mps"  # mps for Mac, cuda for NVIDIA, cpu for fallback
    use_cpu_offload: bool = True  # Essential for 4GB VRAM
    
    # Crypto Payments
    payment_wallet_address: str = ""
    
    # Subscription Limits (configurable via env)
    limit_starter_credits: int = 50
    limit_creator_credits: int = 1500
    limit_agency_credits: int = 10000

    @property
    def tier_limits(self):
        return {
            "starter": {
                "credits": self.limit_starter_credits,
                "characters": 1,
                "private": False,
                "watermark": True,
                "priority": 0
            },
            "creator": {
                "credits": self.limit_creator_credits,
                "characters": 5,
                "private": True,
                "watermark": False,
                "priority": 1
            },
            "agency": {
                "credits": self.limit_agency_credits,
                "characters": 999,
                "private": True,
                "watermark": False,
                "priority": 2
            }
        }
    
    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001", "http://127.0.0.1:3000"]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    settings = Settings()
    
    # Ensure directories exist
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    settings.models_dir.mkdir(parents=True, exist_ok=True)
    settings.temp_dir.mkdir(parents=True, exist_ok=True)
    
    return settings
