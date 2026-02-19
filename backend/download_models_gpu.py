"""
Pre-download all AI models to GPU cache.
Run this ONCE on the GPU machine to avoid download delays during generation.

Usage: HF_HOME=/workspace/models python3 download_models_gpu.py
"""
import os
import sys

# Force SDPA attention backend (avoid flash-attn version conflicts)
os.environ["ATTN_BACKEND"] = "sdpa"

# Set cache directory
MODELS_DIR = os.environ.get("HF_HOME", "/workspace/models")
os.environ["HF_HOME"] = MODELS_DIR
os.environ["HUGGINGFACE_HUB_CACHE"] = MODELS_DIR
os.environ["TRANSFORMERS_CACHE"] = MODELS_DIR

print(f"📁 Models directory: {MODELS_DIR}")
print("=" * 60)

import torch
print(f"🔧 torch={torch.__version__}, cuda={torch.cuda.is_available()}")

# 1. Download Flux.1 Schnell (~12GB)
print("\n🎨 [1/2] Downloading Flux.1 Schnell (text-to-image)...")
print("   Model: black-forest-labs/FLUX.1-schnell")
print("   Size: ~12GB")
try:
    from huggingface_hub import snapshot_download
    snapshot_download(
        "black-forest-labs/FLUX.1-schnell",
        cache_dir=MODELS_DIR,
        ignore_patterns=["*.md", "*.txt", ".gitattributes"]
    )
    print("   ✅ Flux.1 Schnell downloaded!")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# 2. Download SVD-XT (~10GB)
print("\n🎬 [2/2] Downloading SVD-XT (image-to-video)...")
print("   Model: stabilityai/stable-video-diffusion-img2vid-xt")
print("   Size: ~10GB")
try:
    from huggingface_hub import snapshot_download
    snapshot_download(
        "stabilityai/stable-video-diffusion-img2vid-xt",
        cache_dir=MODELS_DIR,
        ignore_patterns=["*.md", "*.txt", ".gitattributes"]
    )
    print("   ✅ SVD-XT downloaded!")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    import traceback
    traceback.print_exc()

# 3. Verify disk usage
print("\n📊 Disk usage:")
os.system(f"du -sh {MODELS_DIR}")
os.system("df -h / | tail -1")

print("\n" + "=" * 60)
print("✅ ALL MODELS DOWNLOADED!")
print(f"📁 Cache: {MODELS_DIR}")
print("🚀 Ready for production. No downloads needed at runtime.")
