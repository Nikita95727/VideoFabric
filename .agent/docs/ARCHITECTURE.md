# VideoFabric Architecture

## System Overview

**Platform type**: AI Model Studio for Adult Content Creators (18+)
**Core flow**: Create AI Model → Generate Content → Publish → Analyze

```mermaid
graph TB
    subgraph Frontend["Frontend (Next.js 14)"]
        UI[React UI]
        MODELS[Model Manager]
        GEN[Generator]
        PUB[Publisher]
    end
    
    subgraph Backend["Backend (FastAPI)"]
        API[REST API :8000]
        WS[WebSocket]
        AUTH[Auth Service]
    end
    
    subgraph Queue["Task Queue"]
        REDIS[(Redis)]
        CELERY[Celery Worker]
    end
    
    subgraph AI["AI Pipelines"]
        PROMPT[Prompt Builder]
        SDXL[SDXL Text→Image]
        SVD[SVD Image→Video]
    end
    
    subgraph External["External Platforms"]
        OF[OnlyFans]
        FAN[Fansly]
        TW[Twitter]
        TG[Telegram]
    end
    
    UI --> API
    API --> REDIS --> CELERY
    CELERY --> PROMPT --> SDXL --> SVD
    API --> OF & FAN & TW & TG
```

## Core Components

### Backend (FastAPI)
| File | Purpose |
|------|---------|
| `main.py` | API routes, WebSocket |
| `tasks.py` | Celery background jobs |
| `config.py` | Settings from .env |
| `models.py` | Pydantic schemas |

### AI Pipelines
| Pipeline | Model | Function |
|----------|-------|----------|
| SDXL | stable-diffusion-xl-base-1.0 | Text → Image |
| SVD | stable-video-diffusion-img2vid-xt | Image → Video |
| Prompt Builder | - | Injects character appearance |

### Frontend (Next.js)
| Component | Purpose |
|-----------|---------|
| GeneratorTabs | Text/Image to Video form |
| JobQueue | Active jobs with progress |
| Gallery | Generated content grid |
| ModelLibrary | AI model management |

## Key Concept: Character = AI Model

User creates a "model" (character) with:
- **Appearance**: Physical description injected into every prompt
- **Style**: Art style, lighting, mood preferences
- **References**: Images for visual consistency

All generations linked to this model → consistent character across content.

## Data Flow

```
1. User creates AI Model (character) with appearance description
2. User types action prompt: "dancing at a party"
3. Prompt Builder: character.appearance + user_prompt
4. SDXL generates image with combined prompt
5. SVD animates image into video
6. Result linked to character in database
7. User publishes to OnlyFans/Fansly via Publishing Hub
```

## Ports
| Service | Port |
|---------|------|
| Frontend | 3000 |
| Backend | 8000 |
| Redis | 6379 |

## Running Locally

```bash
# Terminal 1: Redis
docker compose up -d redis

# Terminal 2: Backend
cd backend && source ../venv/bin/activate
uvicorn main:app --reload --port 8000

# Terminal 3: Celery Worker
cd backend && source ../venv/bin/activate
celery -A tasks worker --loglevel=info

# Terminal 4: Frontend
cd frontend && npm run dev
```

## No Content Filtering

This platform intentionally has **no NSFW filters**. 
All content moderation is user's responsibility.
