# VideoFabric Code Guidelines

## Project Structure

```
VideoFabric/
├── backend/
│   ├── main.py              # FastAPI app, routes, WebSocket
│   ├── tasks.py             # Celery tasks
│   ├── config.py            # Settings (Pydantic)
│   ├── models.py            # Request/Response schemas
│   └── pipelines/
│       ├── __init__.py      # Pipeline exports
│       ├── manager.py       # Singleton manager
│       ├── sdxl_pipeline.py # Text-to-image
│       └── svd_pipeline.py  # Image-to-video
├── frontend/
│   └── src/
│       ├── app/             # Next.js App Router
│       │   ├── page.tsx     # Main page
│       │   └── layout.tsx   # Root layout
│       └── components/      # React components
└── .agent/                  # Agent documentation (this folder)
```

## Adding a New API Endpoint

1. **Define schema** in `backend/models.py`:
```python
class MyRequest(BaseModel):
    field: str
    optional_field: int = 10

class MyResponse(BaseModel):
    result: str
```

2. **Add route** in `backend/main.py`:
```python
@app.post("/api/my-endpoint", response_model=MyResponse)
async def my_endpoint(request: MyRequest):
    # Implementation
    return MyResponse(result="done")
```

3. **Update frontend** call in relevant component.

## Adding a New AI Pipeline

1. Create `backend/pipelines/my_pipeline.py`:
```python
class MyPipeline:
    def __init__(self):
        self.pipe = None
        self.is_loaded = False
    
    def load(self, progress_callback=None):
        # Load model from HuggingFace
        pass
    
    def generate(self, **kwargs):
        # Run inference
        pass
    
    def unload(self):
        # Free memory
        del self.pipe
        gc.collect()
```

2. Register in `backend/pipelines/manager.py`:
```python
from .my_pipeline import MyPipeline

class PipelineManager:
    def __init__(self):
        self._my_pipe = None
```

3. Export in `backend/pipelines/__init__.py`

## Adding a Celery Task

In `backend/tasks.py`:
```python
@celery_app.task(bind=True, name="tasks.my_task")
def my_task(self, job_id: str, **params):
    try:
        update_job_progress(job_id, "Starting...", 0)
        
        # Do work...
        
        update_job_progress(job_id, "Complete!", 100, status="completed")
        return {"status": "completed"}
    except Exception as e:
        update_job_progress(job_id, f"Error: {e}", 0, status="failed")
        raise
```

## Frontend Components

### Creating a New Component

```tsx
// components/MyComponent.tsx
'use client';

import styles from './MyComponent.module.css';

interface MyComponentProps {
    title: string;
    onAction: () => void;
}

export function MyComponent({ title, onAction }: MyComponentProps) {
    return (
        <div className={styles.container}>
            <h2>{title}</h2>
            <button onClick={onAction}>Action</button>
        </div>
    );
}
```

### CSS Modules Pattern

```css
/* components/MyComponent.module.css */
.container {
    background: var(--glass-bg);
    backdrop-filter: blur(20px);
    border-radius: 16px;
    padding: 24px;
}
```

## Configuration

### Adding a New Setting

1. Add to `backend/config.py`:
```python
class Settings(BaseSettings):
    my_setting: str = "default"
```

2. Add to `.env.example`:
```
MY_SETTING=value
```

## Memory Management

**Critical**: Always unload models when switching pipelines:

```python
# In PipelineManager
def generate_video(self, ...):
    if self._current_pipeline == "sdxl":
        self._unload_all()  # Free SDXL memory first
    # Then load SVD...
```

## Error Handling

Backend errors should:
1. Update job status to "failed" in Redis
2. Include error message for user display
3. Raise exception for Celery retry logic

```python
except Exception as e:
    update_job_progress(job_id, f"Error: {str(e)}", 0, status="failed")
    raise
```

## Testing Locally

```bash
# Terminal 1: Redis
docker-compose up -d redis

# Terminal 2: Backend
cd backend && source venv/bin/activate
uvicorn main:app --reload --port 8000

# Terminal 3: Celery
cd backend && source venv/bin/activate
celery -A tasks worker --loglevel=info

# Terminal 4: Frontend
cd frontend && npm run dev
```
