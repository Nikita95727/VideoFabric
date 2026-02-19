"""
VideoFabric Model Downloader
Downloads SDXL and SVD models from HuggingFace.
"""
from huggingface_hub import snapshot_download
from pathlib import Path
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
HF_TOKEN = os.getenv("HF_TOKEN")

# Models directory
MODELS_DIR = Path(__file__).parent / "models"
MODELS_DIR.mkdir(exist_ok=True)

print("🎬 VideoFabric Model Downloader")
print("=" * 50)
print(f"📁 Models will be saved to: {MODELS_DIR}")
if HF_TOKEN:
    print("🔑 HF_TOKEN found in environment.")
else:
    print("⚠️  HF_TOKEN not found. Public models only.")
print()

# Models to download
MODELS = [
    ("madebyollin/sdxl-vae-fp16-fix", "SDXL VAE (fp16 fix)"),
    ("stabilityai/stable-diffusion-xl-base-1.0", "SDXL Base 1.0"),
    ("stabilityai/stable-diffusion-xl-refiner-1.0", "SDXL Refiner 1.0"),
    ("stabilityai/stable-video-diffusion-img2vid-xt", "Stable Video Diffusion"),
]

for model_id, name in MODELS:
    print(f"📥 Downloading {name}...")
    print(f"   {model_id}")
    try:
        # caching to the same dir used by the pipeline
        snapshot_download(
            repo_id=model_id,
            cache_dir=MODELS_DIR,
            resume_download=True,
            token=HF_TOKEN,
        )
        print(f"   ✅ Done!")
    except Exception as e:
        print(f"   ❌ Error: {e}")
    print()

print("=" * 50)
print("✅ All models downloaded!")
print(f"📁 Location: {MODELS_DIR}")
