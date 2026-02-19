# VideoFabric 🎬

AI-powered video generation platform with complete creative freedom.

## Features

- **Text-to-Video**: Generate videos from text descriptions
- **Image-to-Video**: Animate any image into a video
- **Full Freedom**: No content restrictions or censorship
- **Local Processing**: All generation happens on your machine
- **Beautiful UI**: Modern dark theme with glassmorphism effects

## Tech Stack

- **Frontend**: Next.js 14 + TypeScript + CSS Modules
- **Backend**: FastAPI + Python 3.11
- **Queue**: Celery + Redis
- **AI**: SDXL + Stable Video Diffusion (diffusers)

## Requirements

- macOS with Apple Silicon or Intel + AMD GPU
- Python 3.11+
- Node.js 18+
- Docker (for Redis)
- ~20GB disk space for AI models

## Quick Start

1. **Clone and setup**:
```bash
cd VideoFabric
cp .env.example .env
```

2. **Start Redis**:
```bash
docker-compose up -d redis
```

3. **Setup Backend**:
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

4. **Start Backend API** (Terminal 1):
```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

5. **Start Celery Worker** (Terminal 2):
```bash
cd backend
source venv/bin/activate
celery -A tasks worker --loglevel=info --concurrency=1
```

6. **Setup & Start Frontend** (Terminal 3):
```bash
cd frontend
npm install
npm run dev
```

7. **Open** http://localhost:3000

## First Run

On first generation, models will be downloaded from HuggingFace (~15GB total):
- SDXL Base: ~6.5GB
- SDXL VAE: ~300MB
- SVD: ~8GB

This is a one-time download.

## Generation Times (CPU Mode)

| Task | Resolution | Frames | Time |
|------|------------|--------|------|
| SDXL Image | 1024×1024 | - | 5-15 min |
| SVD Video | 1024×576 | 25 | 2-4 hours |
| Full T2V | 1024×1024→576 | 25 | 2-4.5 hours |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/generate/text-to-video` | Create text-to-video job |
| POST | `/api/generate/image-to-video` | Create image-to-video job |
| GET | `/api/jobs/{id}` | Get job status |
| WS | `/ws/jobs/{id}` | Real-time progress |
| GET | `/api/gallery` | List generated videos |
| GET | `/health` | Health check |

## Project Structure

```
VideoFabric/
├── backend/
│   ├── main.py          # FastAPI app
│   ├── tasks.py         # Celery tasks
│   ├── config.py        # Configuration
│   ├── models.py        # Pydantic schemas
│   └── pipelines/       # AI pipeline wrappers
│       ├── sdxl_pipeline.py
│       ├── svd_pipeline.py
│       └── manager.py
├── frontend/
│   ├── src/
│   │   ├── app/         # Next.js pages
│   │   └── components/  # React components
│   └── package.json
├── outputs/             # Generated videos
├── models/              # Downloaded AI models
├── docker-compose.yml   # Redis container
└── start.sh            # Quick start script
```

## Legal

This platform provides unrestricted AI generation capabilities. Users accept full legal responsibility for all content they create. See the Terms of Service modal for details.

## License

MIT
