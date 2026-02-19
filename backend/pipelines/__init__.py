"""
VideoFabric AI Pipelines
Optimized pipelines for SDXL and SVD with memory management.
"""
# Lazy imports to avoid loading torch at module import time
__all__ = ["SDXLPipeline", "SVDPipeline", "PipelineManager"]
