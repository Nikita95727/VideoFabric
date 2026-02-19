# VideoFabric Troubleshooting Guide

## Common Issues

### 🔴 Redis Connection Error

**Symptom**: `Connection refused` or API returns `redis_connected: false`

**Solution**:
```bash
# Check if Redis is running
docker ps | grep redis

# Start Redis if not running
docker-compose up -d redis

# Verify connection
redis-cli ping
# Should return: PONG
```

---

### 🔴 Celery Worker Not Processing Tasks

**Symptom**: Jobs stuck in "pending" forever

**Checks**:
```bash
# Is worker running?
ps aux | grep celery

# Start worker if needed
cd backend
source venv/bin/activate
celery -A tasks worker --loglevel=info
```

**Common causes**:
- Worker crashed from OOM (check `num_frames`, lower if needed)
- Redis not reachable
- Task name mismatch

---

### 🔴 Out of Memory (OOM)

**Symptom**: Process killed, `RuntimeError: MPS out of memory`

**Solutions**:

1. **Reduce frames**: Lower `num_frames` from 25 to 14
2. **Reduce resolution**: Use 768x768 instead of 1024x1024
3. **Enable CPU offload**: Set `USE_CPU_OFFLOAD=true` in `.env`
4. **Close other apps**: Free up RAM before generating

**Monitor memory**:
```bash
# Watch memory usage
watch -n 1 'memory_pressure'
```

---

### 🔴 Model Loading Fails

**Symptom**: `OSError: Can't load model` or download fails

**Solutions**:

1. **Check HuggingFace token**:
```bash
# Verify token is set
echo $HF_TOKEN

# Or check .env
cat .env | grep HF_TOKEN
```

2. **Manual download**:
```bash
cd /Users/macbook/Documents/VideoFabric
python download_models.py
```

3. **Clear corrupted cache**:
```bash
rm -rf models/*
rm -rf hf_cache/*
# Then re-download
```

---

### 🔴 WebSocket Connection Failed

**Symptom**: Progress not updating in UI

**Checks**:

1. **Next.js proxy**: Ensure `next.config.js` has WebSocket rewrite:
```javascript
{ source: '/ws/:path*', destination: 'http://localhost:8000/ws/:path*' }
```

2. **Backend running**: Check port 8000 is active
```bash
lsof -i :8000
```

3. **Browser console**: Check for WebSocket errors in DevTools

---

### 🔴 CORS Errors

**Symptom**: `Access-Control-Allow-Origin` errors in browser

**Solution**: Add frontend URL to `backend/config.py`:
```python
cors_origins: list[str] = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://your-domain.com"  # Add if needed
]
```

---

### 🔴 Video Not Playing

**Symptom**: Video generated but won't play in browser

**Causes**:
1. **Corrupted output**: Check file size (`ls -lh outputs/`)
2. **Codec issue**: Ensure `imageio-ffmpeg` is installed
3. **Static mount**: Verify `/outputs` is mounted in `main.py`

**Fix corrupted videos**:
```bash
# Re-encode with ffmpeg
ffmpeg -i outputs/bad.mp4 -c:v libx264 outputs/fixed.mp4
```

---

### 🔴 Import Errors in Backend

**Symptom**: `ModuleNotFoundError` when starting

**Solutions**:

1. **Activate venv**:
```bash
cd backend
source venv/bin/activate
```

2. **Reinstall dependencies**:
```bash
pip install -r requirements.txt
```

3. **Check relative imports**: Backend uses relative imports, run from parent:
```bash
cd backend
uvicorn main:app --reload
# NOT: python main.py
```

---

### 🔴 Apple Silicon MPS Issues

**Symptom**: MPS errors, fallback to CPU

**Current workaround**: SVD runs on CPU by design (MPS instability)

**In `svd_pipeline.py`**:
```python
self.pipe.to("cpu")  # Not MPS
```

---

## Performance Optimization

### Speed Up Generation

| Setting | Impact | Tradeoff |
|---------|--------|----------|
| `num_inference_steps=20` | -30% time | Slightly lower quality |
| `num_frames=14` | -50% time | Shorter video |
| `decode_chunk_size=4` | Less RAM | Slower decoding |

### Monitor Progress

Check Redis for job status:
```bash
redis-cli
> GET job:YOUR_JOB_ID:progress
```

Check Celery logs:
```bash
celery -A tasks worker --loglevel=debug
```

---

## Log Locations

| Log | Location |
|-----|----------|
| Backend | Terminal running uvicorn |
| Celery | Terminal running worker |
| Frontend | Terminal running `npm run dev` |
| Docker | `docker-compose logs redis` |
