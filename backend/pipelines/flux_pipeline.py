"""
Flux.1 Pipeline for GPU operation.
Generates high-quality images from text prompts using Flux.1 Schnell.
Optimized for RTX 4090 (24GB VRAM).
"""
import gc
import torch
from pathlib import Path
from typing import Optional, Callable
from PIL import Image
from diffusers import FluxPipeline as DiffusersFluxPipeline
from diffusers.utils import logging

from config import get_settings

logging.set_verbosity_error()
settings = get_settings()


class FluxPipeline:
    """
    Flux.1 Schnell text-to-image pipeline.
    Fast, high-quality generation on GPU.
    ~3-5 seconds per image on RTX 4090.
    """
    
    def __init__(self):
        self.pipe: Optional[DiffusersFluxPipeline] = None
        self.device = settings.device if settings.device != "mps" else "cpu"
        self.is_loaded = False
    
    def load(self, progress_callback: Optional[Callable[[str, float], None]] = None) -> None:
        """Load Flux.1 Schnell model."""
        if self.is_loaded:
            return
        
        if progress_callback:
            progress_callback("Loading Flux.1 Schnell model...", 10)
        
        # Use float16 on CUDA for speed + memory efficiency
        dtype = torch.float16 if self.device == "cuda" else torch.float32
        
        self.pipe = DiffusersFluxPipeline.from_pretrained(
            settings.flux_model,
            torch_dtype=dtype,
            cache_dir=settings.models_dir
        )
        
        if progress_callback:
            progress_callback("Moving model to GPU...", 50)
        
        self.pipe.to(self.device)
        
        # Enable memory optimizations
        if self.device == "cuda":
            self.pipe.enable_vae_slicing()
            self.pipe.enable_vae_tiling()
        
        if progress_callback:
            progress_callback("Flux.1 ready!", 60)
        
        self.is_loaded = True

    def generate(
        self,
        prompt: str,
        negative_prompt: str = "",  # Flux doesn't use negative prompts well
        width: int = 1024,
        height: int = 1024,
        guidance_scale: float = 0.0,  # Schnell works best with 0 guidance
        num_inference_steps: int = 4,  # Schnell needs only 4 steps!
        seed: Optional[int] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> Image.Image:
        """
        Generate image using Flux.1 Schnell.
        Only 4 steps needed for high-quality output.
        """
        if not self.is_loaded:
            self.load(progress_callback)
        
        if progress_callback:
            progress_callback("Generating image with Flux.1...", 0)
        
        generator = None
        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)
        
        def step_callback(pipe, step_index, timestep, callback_kwargs):
            if progress_callback:
                pct = ((step_index + 1) / num_inference_steps) * 100
                progress_callback(f"Step {step_index+1}/{num_inference_steps}", pct)
            return callback_kwargs
        
        with torch.no_grad():
            image = self.pipe(
                prompt=prompt,
                width=width,
                height=height,
                guidance_scale=guidance_scale,
                num_inference_steps=num_inference_steps,
                generator=generator,
                callback_on_step_end=step_callback
            ).images[0]
        
        if progress_callback:
            progress_callback("Image generation complete", 100)
        
        return image
    
    def unload(self) -> None:
        """Unload pipeline and free memory."""
        if self.pipe is not None:
            del self.pipe
            self.pipe = None
            
        self.is_loaded = False
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
