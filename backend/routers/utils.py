from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from utils.prompt import optimize_prompt as optimize_func, count_tokens

router = APIRouter(
    prefix="/api/utils",
    tags=["utilities"]
)


class PromptCheckRequest(BaseModel):
    prompt: str = Field(..., min_length=1)


class PromptCheckResponse(BaseModel):
    token_count: int
    is_valid: bool
    warning: Optional[str] = None
    optimized_prompt: Optional[str] = None


@router.post("/check-prompt", response_model=PromptCheckResponse)
async def check_prompt(request: PromptCheckRequest):
    """
    Check prompt token count and provide optimization if needed.
    """
    count = count_tokens(request.prompt)
    limit = 77  # CLIP limit
    
    response = PromptCheckResponse(
        token_count=count,
        is_valid=count <= limit
    )
    
    if count > limit:
        response.warning = f"Prompt length ({count} tokens) exceeds model limit ({limit}). Tail will be truncated."
        # Attempt optimization
        optimized = optimize_func(request.prompt)
        opt_count = count_tokens(optimized)
        
        if opt_count < count:
            response.optimized_prompt = optimized
            
    return response


@router.post("/optimize-prompt", response_model=PromptCheckResponse)
async def optimize_prompt_endpoint(request: PromptCheckRequest):
    """
    Force optimization of a prompt.
    """
    optimized = optimize_func(request.prompt)
    count = count_tokens(optimized)
    
    return PromptCheckResponse(
        token_count=count,
        is_valid=count <= 77,
        optimized_prompt=optimized
    )
