"""
Celery Tasks for AI Generation
Background tasks for text-to-video and image-to-video.
"""
import json
import time
from datetime import datetime
from pathlib import Path
from uuid import UUID

from celery import Celery
from celery.result import AsyncResult
import redis

from config import get_settings
# NOTE: pipeline_manager is imported LAZILY inside task functions
# so that the API server (VPS) can import this module without torch/diffusers

settings = get_settings()

# Initialize Celery
celery_app = Celery(
    "videofabric",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=14400,  # 4 hours max
    worker_prefetch_multiplier=1,  # One task at a time
    worker_concurrency=1,  # Single worker for memory
)

# Redis client for progress updates
redis_client = redis.from_url(settings.redis_url)


def update_job_progress(job_id: str, message: str, progress: float, status: str = "processing"):
    """Update job progress in Redis for WebSocket broadcast."""
    data = {
        "job_id": job_id,
        "status": status,
        "progress": round(progress, 1),
        "message": message,
        "updated_at": datetime.utcnow().isoformat()
    }
    redis_client.set(f"job:{job_id}:progress", json.dumps(data))
    redis_client.publish(f"job:{job_id}", json.dumps(data))


def save_job_result(job_id: str, job_type: str, prompt: str, 
                    video_path: Path, thumbnail_path: Path):
    """Save completed job to Redis for gallery."""
    data = {
        "job_id": job_id,
        "job_type": job_type,
        "prompt": prompt,
        "video_url": f"/outputs/{video_path.name}",
        "thumbnail_url": f"/outputs/{thumbnail_path.name}",
        "created_at": datetime.utcnow().isoformat()
    }
    redis_client.lpush("gallery:items", json.dumps(data))
    redis_client.ltrim("gallery:items", 0, 99)  # Keep last 100


def save_image_result(job_id: str, prompt: str, image_path: Path, creator_name: str = "Unknown"):
    """Save completed image job to Redis for gallery."""
    data = {
        "job_id": job_id,
        "job_type": "text_to_image",
        "prompt": prompt,
        "image_url": f"/outputs/{image_path.name}",
        "creator_name": creator_name,
        "created_at": datetime.utcnow().isoformat()
    }
    redis_client.lpush("gallery:items", json.dumps(data))
    redis_client.ltrim("gallery:items", 0, 99)


@celery_app.task(bind=True, name="tasks.text_to_image")
def text_to_image_task(
    self,
    job_id: str,
    prompt: str,
    negative_prompt: str = "blurry, low quality, distorted",
    width: int = 1024,
    height: int = 1024,
    guidance_scale: float = 7.5,
    num_inference_steps: int = 30,
    seed: int = None,
    creator_name: str = "Unknown"
):
    """
    Text-to-image generation task.
    Uses SDXL to generate a single image.
    """
    try:
        from pipelines.manager import pipeline_manager
        update_job_progress(job_id, "Starting text-to-image generation...", 0)
        
        def progress_callback(message: str, progress: float):
            update_job_progress(job_id, message, progress)
        
        # Generate image
        output_path = settings.output_dir / f"{job_id}.png"
        
        image = pipeline_manager.text_to_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            guidance_scale=guidance_scale,
            num_inference_steps=num_inference_steps,
            seed=seed,
            progress_callback=progress_callback
        )
        
        # Save image
        image.save(output_path)
        update_job_progress(job_id, "Image saved!", 100)
        
        # Save to gallery
        save_image_result(job_id, prompt, output_path, creator_name)
        
        # Mark completed
        update_job_progress(job_id, "Generation complete!", 100, status="completed")
        
        return {"job_id": job_id, "status": "completed", "image_url": f"/outputs/{job_id}.png"}
        
    except Exception as e:
        update_job_progress(job_id, f"Error: {str(e)}", 0, status="failed")
        raise


@celery_app.task(bind=True, name="tasks.text_to_video")
def text_to_video_task(
    self,
    job_id: str,
    prompt: str,
    negative_prompt: str = "blurry, low quality, distorted",
    width: int = 1024,
    height: int = 1024,
    num_frames: int = 25,
    fps: int = 6,
    guidance_scale: float = 7.5,
    num_inference_steps: int = 30,
    motion_bucket_id: int = 127,
    seed: int = None
):
    """
    Text-to-video generation task.
    1. Generate image with SDXL
    2. Animate with SVD
    """
    try:
        from pipelines.manager import pipeline_manager
        update_job_progress(job_id, "Starting text-to-video generation...", 0)
        
        def progress_callback(message: str, progress: float):
            update_job_progress(job_id, message, progress)
        
        # Generate
        output_path = settings.output_dir / f"{job_id}.mp4"
        
        image, video_path = pipeline_manager.text_to_video(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image_width=width,
            image_height=height,
            num_frames=num_frames,
            fps=fps,
            motion_bucket_id=motion_bucket_id,
            guidance_scale=guidance_scale,
            seed=seed,
            output_path=output_path,
            progress_callback=progress_callback
        )
        
        # Save thumbnail
        thumbnail_path = settings.output_dir / f"{job_id}_thumb.jpg"
        image.save(thumbnail_path, "JPEG", quality=85)
        
        # Save to gallery
        save_job_result(job_id, "text_to_video", prompt, video_path, thumbnail_path)
        
        update_job_progress(job_id, "Complete!", 100, status="completed")
        
        return {
            "status": "completed",
            "video_url": f"/outputs/{video_path.name}",
            "thumbnail_url": f"/outputs/{thumbnail_path.name}"
        }
        
    except Exception as e:
        update_job_progress(job_id, f"Error: {str(e)}", 0, status="failed")
        raise


@celery_app.task(bind=True, name="tasks.image_to_video")
def image_to_video_task(
    self,
    job_id: str,
    image_path: str,
    prompt: str = "",
    num_frames: int = 25,
    fps: int = 6,
    motion_bucket_id: int = 127,
    noise_aug_strength: float = 0.02,
    decode_chunk_size: int = 8,
    seed: int = None
):
    """
    Image-to-video generation task.
    Animates an uploaded image using SVD.
    """
    try:
        from pipelines.manager import pipeline_manager
        from PIL import Image
        update_job_progress(job_id, "Starting image-to-video generation...", 0)
        
        # Load input image
        image = Image.open(image_path).convert("RGB")
        
        def progress_callback(message: str, progress: float):
            update_job_progress(job_id, message, progress)
        
        # Generate video
        output_path = settings.output_dir / f"{job_id}.mp4"
        
        video_path = pipeline_manager.generate_video(
            image=image,
            num_frames=num_frames,
            fps=fps,
            motion_bucket_id=motion_bucket_id,
            noise_aug_strength=noise_aug_strength,
            decode_chunk_size=decode_chunk_size,
            seed=seed,
            output_path=output_path,
            progress_callback=progress_callback
        )
        
        # Save thumbnail from input image
        thumbnail_path = settings.output_dir / f"{job_id}_thumb.jpg"
        thumb = image.copy()
        thumb.thumbnail((512, 512))
        thumb.save(thumbnail_path, "JPEG", quality=85)
        
        # Save to gallery
        save_job_result(job_id, "image_to_video", prompt or "Image animation", 
                       video_path, thumbnail_path)
        
        update_job_progress(job_id, "Complete!", 100, status="completed")
        
        return {
            "status": "completed",
            "video_url": f"/outputs/{video_path.name}",
            "thumbnail_url": f"/outputs/{thumbnail_path.name}"
        }
        
    except Exception as e:
        update_job_progress(job_id, f"Error: {str(e)}", 0, status="failed")
        raise
