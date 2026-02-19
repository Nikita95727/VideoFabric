"""
Stable Video Diffusion Pipeline for image-to-video.
Optimized for CPU execution on Mac.
"""
import gc
import torch
from pathlib import Path
from typing import Optional, Callable
from PIL import Image
from diffusers import StableVideoDiffusionPipeline
from diffusers.utils import export_to_video, logging

from config import get_settings

logging.set_verbosity_error()
settings = get_settings()


class SVDPipeline:
    """
    SVD image-to-video pipeline.
    Runs on CPU for Mac compatibility (ARM/no CUDA).
    """
    
    def __init__(self):
        self.pipe: Optional[StableVideoDiffusionPipeline] = None
        self.is_loaded = False
    
    def load(self, progress_callback: Optional[Callable[[str, float], None]] = None) -> None:
        """Load SVD pipeline for CPU inference."""
        if self.is_loaded:
            return
        
        if progress_callback:
            progress_callback("Loading SVD model (this may take a while)...", 20)
        
        # Load pipeline - using CPU for stability on Mac
        self.pipe = StableVideoDiffusionPipeline.from_pretrained(
            settings.svd_model,
            torch_dtype=torch.float32,  # float32 for CPU stability
            cache_dir=settings.models_dir
        )
        
        if progress_callback:
            progress_callback("Moving to CPU...", 60)
        
        # CPU inference for Mac (MPS has issues with SVD)
        self.pipe.to("cpu")
        
        # Enable memory-efficient attention if available
        try:
            self.pipe.enable_attention_slicing("auto")
        except Exception:
            pass
        
        if progress_callback:
            progress_callback("SVD ready", 100)
        
        self.is_loaded = True
    
    def generate(
        self,
        image: Image.Image,
        num_frames: int = 25,
        fps: int = 6,
        motion_bucket_id: int = 127,
        noise_aug_strength: float = 0.02,
        decode_chunk_size: int = 8,
        num_inference_steps: int = 25,
        seed: Optional[int] = None,
        output_path: Optional[Path] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> Path:
        """
        Generate video from input image.
        
        Args:
            image: Input PIL Image (will be resized to 1024x576)
            num_frames: Number of frames to generate (14-50)
            fps: Output video FPS
            motion_bucket_id: Motion intensity (1-255, higher = more motion)
            noise_aug_strength: Noise augmentation for conditioning
            decode_chunk_size: VAE decode chunk size (lower = less memory)
            num_inference_steps: Denoising steps
            seed: Random seed
            output_path: Where to save the video
            progress_callback: Optional callback(message, progress_percent)
        
        Returns:
            Path to generated video file
        """
        if not self.is_loaded:
            self.load(progress_callback)
        
        if progress_callback:
            progress_callback("Preparing image...", 5)
        
        # SVD expects 1024x576 (16:9) images
        target_width = 1024
        target_height = 576
        image = image.convert("RGB")
        image = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
        
        # Setup generator
        generator = None
        if seed is not None:
            generator = torch.Generator(device="cpu").manual_seed(seed)
        
        if progress_callback:
            progress_callback("Starting video generation (this will take 2-4 hours)...", 10)
        
        # Create step callback
        total_steps = num_inference_steps
        def step_callback(pipe, step, timestep, callback_kwargs):
            if progress_callback:
                # Map steps to 10-90% range
                progress = 10 + (step + 1) / total_steps * 80
                remaining_steps = total_steps - step - 1
                progress_callback(
                    f"Generating frames: step {step + 1}/{total_steps} ({remaining_steps} remaining)",
                    progress
                )
            return callback_kwargs
        
        # Generate video frames
        frames = self.pipe(
            image=image,
            num_frames=num_frames,
            motion_bucket_id=motion_bucket_id,
            noise_aug_strength=noise_aug_strength,
            decode_chunk_size=decode_chunk_size,
            num_inference_steps=num_inference_steps,
            generator=generator,
            callback_on_step_end=step_callback
        ).frames[0]
        
        if progress_callback:
            progress_callback("Encoding video...", 95)
        
        # Export to video
        if output_path is None:
            output_path = settings.output_dir / f"video_{seed or 'random'}.mp4"
        
        output_path = Path(output_path)
        export_to_video(frames, str(output_path), fps=fps)
        
        if progress_callback:
            progress_callback("Video generation complete!", 100)
        
        return output_path
    
    def unload(self) -> None:
        """Unload pipeline and free memory."""
        if self.pipe is not None:
            del self.pipe
            self.pipe = None
        
        self.is_loaded = False
        gc.collect()
        
        if torch.backends.mps.is_available():
            torch.mps.empty_cache()
