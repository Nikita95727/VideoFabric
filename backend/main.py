"""
VideoFabric API
FastAPI backend for AI video generation.
"""
import json
import asyncio
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from typing import Optional, List

from fastapi import FastAPI, File, UploadFile, HTTPException, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import redis.asyncio as aioredis

from config import get_settings
from models import (
    TextToImageRequest, TextToVideoRequest, ImageToVideoRequest,
    JobResponse, JobStatusResponse, GalleryResponse, GalleryItem,
    HealthResponse, JobStatus, JobType
)
from tasks import celery_app, text_to_image_task, text_to_video_task, image_to_video_task
from database import init_db, get_db
from sqlalchemy.ext.asyncio import AsyncSession
from routers import auth, characters, marketplace
from auth.dependencies import get_current_user
from models_db import User

settings = get_settings()

# Initialize FastAPI
app = FastAPI(
    title="VideoFabric API",
    description="AI Video Generation Platform - Create videos from text or images",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(auth.router)
app.include_router(characters.router)
app.include_router(marketplace.router)
# New subscription router
from routers import subscription
app.include_router(subscription.router)

from routers.utils import router as utils_router
app.include_router(utils_router)

# Early Access
from routers import early_access
app.include_router(early_access.router)

# Mount static files for outputs
app.mount("/outputs", StaticFiles(directory=str(settings.output_dir)), name="outputs")

# Redis connection
redis_pool: Optional[aioredis.Redis] = None


@app.on_event("startup")
async def startup():
    """Initialize connections on startup."""
    global redis_pool
    redis_pool = await aioredis.from_url(settings.redis_url)
    
    # Initialize database tables
    try:
        await init_db()
        print("Database initialized")
    except Exception as e:
        print(f"Database init skipped (may not be running): {e}")


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown."""
    global redis_pool
    if redis_pool:
        await redis_pool.close()


# =============================================================================
# Health & Status
# =============================================================================

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Check API health and service status."""
    redis_ok = False
    try:
        if redis_pool:
            await redis_pool.ping()
            redis_ok = True
    except Exception:
        pass
    
    return HealthResponse(
        status="healthy" if redis_ok else "degraded",
        redis_connected=redis_ok
    )


# =============================================================================
# Generation Endpoints
# =============================================================================

@app.post("/api/generate/text-to-image", response_model=JobResponse)
async def create_text_to_image(
    request: TextToImageRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new text-to-image generation job.
    Uses SDXL to generate an image from text prompt.
    """
    # Check subscription limits
    from services.subscription import SubscriptionService
    subscription_service = SubscriptionService(db)
    await subscription_service.check_generation_limit(current_user)
    await subscription_service.increment_generation_count(current_user)

    job_id = str(uuid4())
    
    # Full job data for recovery/retry
    job_data = {
        "job_id": job_id,
        "job_type": "text-to-image",
        "prompt": request.prompt,
        "negative_prompt": request.negative_prompt,
        "width": request.width,
        "height": request.height,
        "guidance_scale": request.guidance_scale,
        "num_inference_steps": request.num_inference_steps,
        "seed": request.seed,
        "creator_name": current_user.email,
        "created_at": datetime.utcnow().isoformat()
    }
    
    # Save to Redis (24h TTL)
    await redis_pool.set(f"job:{job_id}:data", json.dumps(job_data), ex=86400)
    
    # Log prompt to file for persistence
    log_dir = settings.output_dir / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / "prompts.jsonl"
    with open(log_file, "a") as f:
        f.write(json.dumps(job_data) + "\n")
    
    # Queue the task
    text_to_image_task.delay(
        job_id=job_id,
        prompt=request.prompt,
        negative_prompt=request.negative_prompt,
        width=request.width,
        height=request.height,
        guidance_scale=request.guidance_scale,
        num_inference_steps=request.num_inference_steps,
        seed=request.seed,
        creator_name=current_user.email
    )
    
    # Save to Database
    from models_db import Generation, JobStatus as DBJobStatus
    new_job = Generation(
        id=uuid4(),  # Use a new UUID or the same as job_id if compatible (job_id is str, DB expects UUID)
        # Actually, let's use the same ID for consistency
        user_id=current_user.id,
        job_type="text_to_image",
        user_prompt=request.prompt,
        final_prompt=request.prompt, # SVD might modify, but for now same
        parameters={
            "width": request.width,
            "height": request.height,
            "seed": request.seed
        },
        status=DBJobStatus.PENDING
    )
    # Use the string job_id converted to UUID for the DB if possible, 
    # but `job_id` above is `str(uuid4())`. 
    # Let's verify if we can set the ID manually on the model. 
    # Yes, `id` is a Column.
    from uuid import UUID
    new_job.id = UUID(job_id)
    
    db.add(new_job)
    await db.commit()
    
    return JobResponse(
        job_id=job_id,
        job_type=JobType.TEXT_TO_IMAGE,
        message="Text-to-image job queued. Should complete in 1-5 minutes."
    )


@app.post("/api/generate/text-to-video", response_model=JobResponse)
async def create_text_to_video(
    request: TextToVideoRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new text-to-video generation job.
    Process: SDXL generates image → SVD animates it.
    """
    # Check subscription limits
    from services.subscription import SubscriptionService
    subscription_service = SubscriptionService(db)
    await subscription_service.check_generation_limit(current_user)
    await subscription_service.increment_generation_count(current_user)

    job_id = str(uuid4())
    
    # Full job data for recovery/retry
    job_data = {
        "job_id": job_id,
        "job_type": "text-to-video",
        "prompt": request.prompt,
        "negative_prompt": request.negative_prompt,
        "width": request.width,
        "height": request.height,
        "num_frames": request.num_frames,
        "fps": request.fps,
        "guidance_scale": request.guidance_scale,
        "num_inference_steps": request.num_inference_steps,
        "seed": request.seed,
        "created_at": datetime.utcnow().isoformat()
    }
    
    # Save to Redis (24h TTL)
    await redis_pool.set(f"job:{job_id}:data", json.dumps(job_data), ex=86400)
    
    # Log prompt to file for persistence
    log_dir = settings.output_dir / "logs"
    log_dir.mkdir(exist_ok=True)
    log_file = log_dir / "prompts.jsonl"
    with open(log_file, "a") as f:
        f.write(json.dumps(job_data) + "\n")
    
    # Queue the task
    text_to_video_task.delay(
        job_id=job_id,
        prompt=request.prompt,
        negative_prompt=request.negative_prompt,
        width=request.width,
        height=request.height,
        num_frames=request.num_frames,
        fps=request.fps,
        guidance_scale=request.guidance_scale,
        num_inference_steps=request.num_inference_steps,
        seed=request.seed
    )
    
    # Save to Database
    from models_db import Generation, JobStatus as DBJobStatus
    from uuid import UUID
    
    new_job = Generation(
        id=UUID(job_id),
        user_id=current_user.id,
        job_type="text_to_video",
        user_prompt=request.prompt,
        final_prompt=request.prompt,
        parameters={
            "width": request.width,
            "height": request.height,
            "num_frames": request.num_frames,
            "fps": request.fps,
            "seed": request.seed
        },
        status=DBJobStatus.PENDING
    )
    db.add(new_job)
    await db.commit()
    
    return JobResponse(
        job_id=job_id,
        job_type=JobType.TEXT_TO_VIDEO,
        message="Text-to-video job queued. This may take 2-4 hours."
    )


@app.post("/api/generate/image-to-video", response_model=JobResponse)
async def create_image_to_video(
    image: UploadFile = File(...),
    prompt: str = "",
    num_frames: int = 25,
    fps: int = 6,
    motion_bucket_id: int = 127,
    seed: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new image-to-video generation job.
    Upload an image and animate it with SVD.
    """
    # Check subscription limits
    from services.subscription import SubscriptionService
    subscription_service = SubscriptionService(db)
    await subscription_service.check_generation_limit(current_user)
    await subscription_service.increment_generation_count(current_user)

    # Validate file type
    if not image.content_type.startswith("image/"):
        raise HTTPException(400, "File must be an image")
    
    job_id = str(uuid4())
    
    # Save uploaded image
    image_path = settings.temp_dir / f"{job_id}_input.png"
    content = await image.read()
    with open(image_path, "wb") as f:
        f.write(content)
    
    # Queue the task
    image_to_video_task.delay(
        job_id=job_id,
        image_path=str(image_path),
        prompt=prompt,
        num_frames=num_frames,
        fps=fps,
        motion_bucket_id=motion_bucket_id,
        seed=seed
    )
    
    # Save to Database
    from models_db import Generation, JobStatus as DBJobStatus
    from uuid import UUID
    
    new_job = Generation(
        id=UUID(job_id),
        user_id=current_user.id,
        job_type="image_to_video",
        user_prompt=prompt,
        final_prompt=prompt,
        parameters={
            "num_frames": num_frames,
            "fps": fps,
            "motion_bucket_id": motion_bucket_id,
            "seed": seed,
            "input_image": str(image_path)
        },
        status=DBJobStatus.PENDING
    )
    db.add(new_job)
    await db.commit()
    
    return JobResponse(
        job_id=job_id,
        job_type=JobType.IMAGE_TO_VIDEO,
        message="Image-to-video job queued. This may take 2-4 hours."
    )


# =============================================================================
# Job Status
# =============================================================================

@app.get("/api/jobs", response_model=List[JobStatusResponse])
async def list_jobs(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = 20,
    offset: int = 0
):
    """List recent jobs for the current user."""
    from sqlalchemy import select, desc
    from models_db import Generation
    
    query = select(Generation).where(
        Generation.user_id == current_user.id
    ).order_by(desc(Generation.created_at)).offset(offset).limit(limit)
    
    result = await db.execute(query)
    jobs = result.scalars().all()
    
    response = []
    for job in jobs:
        # Map DB status to API status
        # Assuming they match mostly
        status = JobStatus(job.status.value)
        
        # Determine success/result URL (video or thumbnail/image)
        # For text-to-image, video_url might be used for the image URL or we need to add image_url to Generation model?
        # The Generation model has video_url and thumbnail_url. 
        # API expects result_url.
        
        response.append(JobStatusResponse(
            job_id=str(job.id),
            status=status,
            job_type=JobType(job.job_type) if job.job_type else JobType.TEXT_TO_VIDEO,
            progress=100 if status == JobStatus.COMPLETED else 0, # We don't store exact progress in DB, only Redis.
            prompt=job.user_prompt,
            created_at=job.created_at,
            result_url=job.video_url, # Or image URL
            thumbnail_url=job.thumbnail_url,
            error=job.error
        ))
        
    return response

@app.get("/api/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    """Get the current status of a generation job."""
    # Try to get progress from Redis
    progress_data = await redis_pool.get(f"job:{job_id}:progress")
    
    if not progress_data:
        # Check Celery task state
        result = celery_app.AsyncResult(job_id)
        if result.state == "PENDING":
            return JobStatusResponse(
                job_id=job_id,
                status=JobStatus.PENDING,
                job_type=JobType.TEXT_TO_VIDEO,  # Default
                progress=0,
                created_at=datetime.utcnow()
            )
        elif result.state == "FAILURE":
            return JobStatusResponse(
                job_id=job_id,
                status=JobStatus.FAILED,
                job_type=JobType.TEXT_TO_VIDEO,
                progress=0,
                created_at=datetime.utcnow(),
                error=str(result.result)
            )
    
    data = json.loads(progress_data)
    status = JobStatus(data.get("status", "processing"))
    
    return JobStatusResponse(
        job_id=job_id,
        status=status,
        job_type=JobType.TEXT_TO_VIDEO,  # Should be stored properly in production
        progress=data.get("progress", 0),
        created_at=datetime.fromisoformat(data.get("updated_at", datetime.utcnow().isoformat())),
        result_url=data.get("video_url"),
        thumbnail_url=data.get("thumbnail_url"),
        error=data.get("message") if status == JobStatus.FAILED else None
    )


@app.post("/api/jobs/{job_id}/retry", response_model=JobResponse)
async def retry_job(job_id: str):
    """
    Retry a failed generation job using its original parameters.
    Creates a new job with the same prompt/settings.
    """
    # 1. Fetch original job data
    data_json = await redis_pool.get(f"job:{job_id}:data")
    if not data_json:
        raise HTTPException(404, "Job data not found (expired or invalid ID)")
    
    job_data = json.loads(data_json)
    
    # 2. Create new job ID
    new_job_id = str(uuid4())
    job_type = job_data.get("job_type", "text-to-video")
    
    # 3. Save new job data (copy original params, update ID/time)
    new_job_data = job_data.copy()
    new_job_data.update({
        "job_id": new_job_id,
        "created_at": datetime.utcnow().isoformat(),
        "original_job_id": job_id  # Link to original
    })
    
    # Save to Redis & Log file
    await redis_pool.set(f"job:{new_job_id}:data", json.dumps(new_job_data), ex=86400)
    
    log_dir = settings.output_dir / "logs"
    log_dir.mkdir(exist_ok=True)
    with open(log_dir / "prompts.jsonl", "a") as f:
        f.write(json.dumps(new_job_data) + "\n")
    
    # 4. Re-queue task based on type
    if job_type == "text-to-video":
        text_to_video_task.delay(
            job_id=new_job_id,
            prompt=job_data.get("prompt"),
            negative_prompt=job_data.get("negative_prompt"),
            width=job_data.get("width", settings.default_image_width),
            height=job_data.get("height", settings.default_image_height),
            num_frames=job_data.get("num_frames", settings.default_video_frames),
            fps=job_data.get("fps", settings.default_video_fps),
            guidance_scale=job_data.get("guidance_scale", 7.5),
            num_inference_steps=job_data.get("num_inference_steps", 30),
            seed=job_data.get("seed")
        )
    elif job_type == "image-to-video":
        # Check if original image exists
        # In stored job_data for image-to-video (not implemented fully above), we'd need image path
        # Assuming we can find it or fail gracefully. For now, text-to-video focus.
        raise HTTPException(501, "Image-to-video retry not yet supported (image file persistence required)")
    
    return JobResponse(
        job_id=new_job_id,
        job_type=JobType(job_type.replace("-", "_")),
        message=f"Retrying job {job_id} as new job {new_job_id}"
    )


# =============================================================================
# WebSocket for Real-time Progress
# =============================================================================

@app.websocket("/ws/jobs/{job_id}")
async def job_progress_websocket(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for real-time job progress updates."""
    await websocket.accept()
    
    pubsub = redis_pool.pubsub()
    await pubsub.subscribe(f"job:{job_id}")
    
    try:
        # Send initial status
        initial = await redis_pool.get(f"job:{job_id}:progress")
        if initial:
            await websocket.send_text(initial.decode())
        
        # Listen for updates
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"].decode())
                
                # Check if job is complete
                data = json.loads(message["data"])
                if data.get("status") in ["completed", "failed"]:
                    break
                    
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe(f"job:{job_id}")


# =============================================================================
# Gallery
# =============================================================================



@app.get("/api/gallery", response_model=GalleryResponse)
async def get_gallery(page: int = 1, per_page: int = 20):
    """Get gallery of generated videos."""
    start = (page - 1) * per_page
    end = start + per_page - 1
    
    items_raw = await redis_pool.lrange("gallery:items", start, end)
    total = await redis_pool.llen("gallery:items")
    
    items = []
    for raw in items_raw:
        try:
            data = json.loads(raw)
            job_type = JobType(data.get("job_type", "text_to_video"))
            
            item = GalleryItem(
                job_id=data["job_id"],
                job_type=job_type,
                prompt=data["prompt"],
                created_at=datetime.fromisoformat(data["created_at"]),
                creator_name=data.get("creator_name", "Unknown")
            )
            
            if job_type == JobType.TEXT_TO_IMAGE:
                item.image_url = data.get("image_url")
            else:
                item.video_url = data.get("video_url")
                item.thumbnail_url = data.get("thumbnail_url")
                item.duration_seconds = 4.0
            
            items.append(item)
        except Exception as e:
            print(f"Error parsing gallery item: {e}")
            continue
    
    return GalleryResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page
    )


@app.delete("/api/gallery/{job_id}")
async def delete_gallery_item(job_id: str, current_user: User = Depends(get_current_user)):
    """Delete an item from the gallery."""
    # Note: efficient removal from list requires value.
    # We scan the list (max 100 items) to find matches.
    all_items = await redis_pool.lrange("gallery:items", 0, -1)
    
    removed_count = 0
    for raw in all_items:
        try:
            data = json.loads(raw)
            if data.get("job_id") == job_id:
                # Security check: only allow creator to delete? 
                # For now, allow any logged-in user to delete for simplicity/demo
                # if data.get("creator_name") != current_user.email: ...
                
                await redis_pool.lrem("gallery:items", 1, raw)
                removed_count += 1
                break # Assuming unique job_ids
        except Exception:
            continue
            
    if removed_count == 0:
        raise HTTPException(404, "Item not found")
        
    return {"message": "Item deleted"}


# =============================================================================
# Legal Disclaimer
# =============================================================================

@app.post("/api/accept-terms")
async def accept_terms():
    """
    Endpoint for accepting terms of service.
    In production, this would store acceptance in a database with user ID.
    """
    return {"accepted": True, "timestamp": datetime.utcnow().isoformat()}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
