import diffusers
import inspect
from diffusers import StableDiffusionXLPipeline

print(f"Diffusers version: {diffusers.__version__}")

# Check signatures
print("SDXL Call signature:")
sig = inspect.signature(StableDiffusionXLPipeline.__call__)
for name, param in sig.parameters.items():
    if 'callback' in name:
        print(f"  {name}: {param.annotation}")

# Check if callback_on_step_end is supported
if 'callback_on_step_end' in sig.parameters:
    print("callback_on_step_end is ENABLED")

if 'callback' in sig.parameters:
    print("legacy callback is ENABLED")
