"""
Pipeline Manager
Handles model loading/unloading and memory management.
Now uses Flux.1 Schnell for image generation (replaces SDXL).
"""
import gc
import torch
from typing import Optional, Callable
from PIL import Image
from pathlib import Path
import threading

from pipelines.flux_pipeline import FluxPipeline
from pipelines.svd_pipeline import SVDPipeline
from config import get_settings

settings = get_settings()


class PipelineManager:
    """
    Singleton manager for AI pipelines.
    Ensures only one heavy model is loaded at a time to conserve memory.
    """
    
    _instance: Optional["PipelineManager"] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> "PipelineManager":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._flux: Optional[FluxPipeline] = None
        self._svd: Optional[SVDPipeline] = None
        self._current_pipeline: Optional[str] = None
        self._initialized = True
    
    def _clear_memory(self) -> None:
        """Force garbage collection and clear GPU cache."""
        gc.collect()
        if torch.backends.mps.is_available():
            torch.mps.empty_cache()
        elif torch.cuda.is_available():
            torch.cuda.empty_cache()
    
    def _unload_all(self) -> None:
        """Unload all pipelines to free memory."""
        if self._flux is not None:
            self._flux.unload()
            self._flux = None
        
        if self._svd is not None:
            self._svd.unload()
            self._svd = None
        
        self._current_pipeline = None
        self._clear_memory()
    
    def generate_image(
        self,
        prompt: str,
        negative_prompt: str = "blurry, low quality, distorted",
        width: int = 1024,
        height: int = 1024,
        guidance_scale: float = 0.0,  # Flux Schnell: 0 guidance
        num_inference_steps: int = 4,  # Flux Schnell: 4 steps!
        seed: Optional[int] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> Image.Image:
        """
        Generate image using Flux.1 Schnell.
        Unloads SVD first if loaded.
        """
        # Unload SVD if loaded (we need the memory)
        if self._current_pipeline == "svd":
            if progress_callback:
                progress_callback("Unloading SVD to free memory...", 0)
            self._unload_all()
        
        # Load Flux if not loaded
        if self._flux is None:
            self._flux = FluxPipeline()
        
        if not self._flux.is_loaded:
            self._flux.load(progress_callback)
        
        self._current_pipeline = "flux"
        
        # Generate
        return self._flux.generate(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            guidance_scale=guidance_scale,
            num_inference_steps=num_inference_steps,
            seed=seed,
            progress_callback=progress_callback
        )
    
    def text_to_image(
        self,
        prompt: str,
        negative_prompt: str = "blurry, low quality, distorted",
        width: int = 1024,
        height: int = 1024,
        guidance_scale: float = 0.0,
        num_inference_steps: int = 4,
        seed: Optional[int] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> Image.Image:
        """
        Generate image using Flux.1 (alias for generate_image).
        Provides consistent naming with text_to_video.
        """
        return self.generate_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=width,
            height=height,
            guidance_scale=guidance_scale,
            num_inference_steps=num_inference_steps,
            seed=seed,
            progress_callback=progress_callback
        )
    
    def generate_video(
        self,
        image: Image.Image,
        num_frames: int = 25,
        fps: int = 6,
        motion_bucket_id: int = 127,
        noise_aug_strength: float = 0.02,
        decode_chunk_size: int = 8,
        seed: Optional[int] = None,
        output_path: Optional[Path] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> Path:
        """
        Generate video from image using SVD.
        Unloads SDXL first if loaded.
        """
        # Unload Flux if loaded (SVD needs all available memory)
        if self._current_pipeline == "flux":
            if progress_callback:
                progress_callback("Unloading Flux to free memory for video...", 0)
            self._unload_all()
        
        # Load SVD if not loaded
        if self._svd is None:
            self._svd = SVDPipeline()
        
        if not self._svd.is_loaded:
            self._svd.load(progress_callback)
        
        self._current_pipeline = "svd"
        
        # Generate
        return self._svd.generate(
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
    
    def text_to_video(
        self,
        prompt: str,
        negative_prompt: str = "blurry, low quality, distorted",
        image_width: int = 1024,
        image_height: int = 1024,
        num_frames: int = 25,
        fps: int = 6,
        motion_bucket_id: int = 127,
        guidance_scale: float = 7.5,
        seed: Optional[int] = None,
        output_path: Optional[Path] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> tuple[Image.Image, Path]:
        """
        Full text-to-video pipeline: SDXL image → SVD video.
        
        Returns:
            Tuple of (generated_image, video_path)
        """
        # Phase 1: Generate image with SDXL
        if progress_callback:
            progress_callback("Phase 1: Generating image from prompt...", 0)
        
        def image_progress(msg: str, pct: float):
            if progress_callback:
                # Map to 0-30% range
                progress_callback(f"[Image] {msg}", pct * 0.3)
        
        image = self.generate_image(
            prompt=prompt,
            negative_prompt=negative_prompt,
            width=image_width,
            height=image_height,
            guidance_scale=guidance_scale,
            seed=seed,
            progress_callback=image_progress
        )
        
        # Save intermediate image
        image_path = settings.output_dir / f"image_{seed or 'random'}.png"
        image.save(image_path)
        
        # Phase 2: Animate with SVD
        if progress_callback:
            progress_callback("Phase 2: Animating image...", 30)
        
        def video_progress(msg: str, pct: float):
            if progress_callback:
                # Map to 30-100% range
                progress_callback(f"[Video] {msg}", 30 + pct * 0.7)
        
        video_path = self.generate_video(
            image=image,
            num_frames=num_frames,
            fps=fps,
            motion_bucket_id=motion_bucket_id,
            seed=seed,
            output_path=output_path,
            progress_callback=video_progress
        )
        
        return image, video_path
    
    def get_status(self) -> dict:
        """Get current pipeline status."""
        return {
            "current_pipeline": self._current_pipeline,
            "flux_loaded": self._flux is not None and self._flux.is_loaded,
            "svd_loaded": self._svd is not None and self._svd.is_loaded
        }


# Global singleton instance
pipeline_manager = PipelineManager()
