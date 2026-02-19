"""
SDXL Pipeline for CPU/MPS operation.
Generates high-quality images from text prompts.
Optimized for Mac without CUDA.
"""
import gc
import torch
from pathlib import Path
from typing import Optional, Callable
from PIL import Image
from diffusers import StableDiffusionXLPipeline, StableDiffusionXLImg2ImgPipeline, AutoencoderKL
from diffusers.utils import logging

from config import get_settings

logging.set_verbosity_error()
settings = get_settings()


class SDXLPipeline:
    """
    SDXL text-to-image pipeline optimized for high quality on CPU/MPS.
    Uses Base + Refiner ensemble and DPM++ scheduler.
    """
    
    def __init__(self):
        self.base_pipe: Optional[StableDiffusionXLPipeline] = None
        self.refiner_pipe: Optional[StableDiffusionXLImg2ImgPipeline] = None
        # Use CPU to ensure we can load both models in system RAM (32GB)
        # MPS is faster but unstable with >10GB allocations on some Macs
        self.device = "cpu" 
        self.is_loaded = False
    
    def load(self, progress_callback: Optional[Callable[[str, float], None]] = None) -> None:
        """Load SDXL Base for CPU operation."""
        if self.is_loaded:
            return
        
        if progress_callback:
            progress_callback("Loading SDXL Base model (high quality)...", 10)
        
        # Load main pipeline - float32 for CPU
        self.base_pipe = StableDiffusionXLPipeline.from_pretrained(
            settings.sdxl_model,
            torch_dtype=torch.float32,
            use_safetensors=True,
            cache_dir=settings.models_dir
        )
        
        # Switch to DPM++ 2M Karras Scheduler for better quality/speed ratio
        from diffusers import DPMSolverMultistepScheduler
        self.base_pipe.scheduler = DPMSolverMultistepScheduler.from_config(
            self.base_pipe.scheduler.config,
            use_karras_sigmas=True,
            algorithm_type="sde-dpmsolver++"
        )
        
        if progress_callback:
            progress_callback("Moving Base to device...", 40)
        
        self.base_pipe.to(self.device)
        self.base_pipe.enable_vae_slicing()
        self.base_pipe.enable_vae_tiling()
        
        if progress_callback:
            progress_callback("Base model ready", 50)
        
        self.is_loaded = True

    def load_refiner(self, progress_callback=None):
        """Load Refiner model on-demand."""
        if self.refiner_pipe is not None:
            return

        if progress_callback:
            progress_callback("Loading SDXL Refiner...", 55)

        # Reuse VAE and Text Encoder from base if compatible to save RAM?
        # For simplicity and stability, load separately first.
        self.refiner_pipe = StableDiffusionXLImg2ImgPipeline.from_pretrained(
            settings.sdxl_refiner,
            text_encoder_2=self.base_pipe.text_encoder_2,
            vae=self.base_pipe.vae,
            torch_dtype=torch.float32,
            use_safetensors=True,
            cache_dir=settings.models_dir,
            variant=None
        )
        
        self.refiner_pipe.to(self.device)
        self.refiner_pipe.enable_vae_slicing()
        self.refiner_pipe.enable_vae_tiling()

    def generate(
        self,
        prompt: str,
        negative_prompt: str = "blurry, low quality, distorted, ugly, bad anatomy",
        width: int = 1024,
        height: int = 1024,
        guidance_scale: float = 7.5,
        num_inference_steps: int = 50,  # Increased for quality
        seed: Optional[int] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> Image.Image:
        """
        Generate image using Ensemble of Expert Denoisers (Base + Refiner).
        """
        if not self.is_loaded:
            self.load(progress_callback)
        
        # Load refiner for the full high-quality pipeline
        self.load_refiner(progress_callback)
        
        if progress_callback:
            progress_callback("Generating image (Base)...", 0)
        
        generator = None
        if seed is not None:
            generator = torch.Generator(device="cpu").manual_seed(seed)
        
        # Split steps: 80% Base, 20% Refiner
        # For 50 steps: 40 steps Base, 10 steps Refiner
        high_noise_frac = 0.8
        
        # --- Stage 1: Base Model ---
        
        # We need to manually calculate prompt embeds if we want to pass them to refiner
        # But simpler approach: just pass prompt to both.
        
        def step_callback(*args, **kwargs):
            # Wrapper to report progress
            step = -1
            # Diffusers args vary by version, inspect blindly
            for arg in args:
                if isinstance(arg, int):
                    step = arg
                    break
            
            if progress_callback and step >= 0:
                # Map 0-num_steps to 0-80% progress
                total_progress = (step / num_inference_steps) * 100
                progress_callback(f"Step {step+1}/{num_inference_steps}", total_progress)
            return kwargs.get('callback_kwargs', {})

        with torch.no_grad():
            image = self.base_pipe(
                prompt=prompt,
                negative_prompt=negative_prompt,
                width=width,
                height=height,
                guidance_scale=guidance_scale,
                num_inference_steps=num_inference_steps,
                denoising_end=high_noise_frac,
                output_type="latent",  # Output latents for Refiner
                generator=generator,
                callback_on_step_end=step_callback
            ).images
            
            # --- Stage 2: Refiner Model ---
            if progress_callback:
                progress_callback("Refining image...", 80)
            
            image = self.refiner_pipe(
                prompt=prompt,
                negative_prompt=negative_prompt,
                num_inference_steps=num_inference_steps,
                denoising_start=high_noise_frac,
                image=image,
                generator=generator
            ).images[0]
        
        if progress_callback:
            progress_callback("Image generation complete", 100)
        
        return image
    
    def unload(self) -> None:
        """Unload pipeline and free memory."""
        if self.base_pipe is not None:
            del self.base_pipe
            self.base_pipe = None
        if self.refiner_pipe is not None:
            del self.refiner_pipe
            self.refiner_pipe = None
            
        self.is_loaded = False
        gc.collect()
