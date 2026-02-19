# VideoFabric API Reference

Base URL: `http://localhost:8000`

## Health & Status

### GET /health

Check API health and Redis connectivity.

**Response** `HealthResponse`:
```json
{
  "status": "healthy",
  "redis_connected": true
}
```

---

## Generation Endpoints

### POST /api/generate/text-to-video

Create a text-to-video generation job.

**Request Body** `TextToVideoRequest`:
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| prompt | string | required | Text description of video |
| negative_prompt | string | "blurry, low quality..." | What to avoid |
| width | int | 1024 | Image width (512-1536) |
| height | int | 1024 | Image height (512-1536) |
| num_frames | int | 25 | Video frames (14-50) |
| fps | int | 6 | Frames per second |
| guidance_scale | float | 7.5 | CFG scale (1-20) |
| num_inference_steps | int | 30 | Denoising steps |
| seed | int | null | Random seed |

**Response** `JobResponse`:
```json
{
  "job_id": "uuid",
  "job_type": "text_to_video",
  "message": "Text-to-video job queued. This may take 2-4 hours."
}
```

---

### POST /api/generate/image-to-video

Create image-to-video job. Uses multipart form data.

**Form Fields**:
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| image | file | required | Image file (JPG/PNG/WebP) |
| prompt | string | "" | Motion description |
| num_frames | int | 25 | Video frames |
| fps | int | 6 | Frames per second |
| motion_bucket_id | int | 127 | Motion intensity (1-255) |
| seed | int | null | Random seed |

**Response**: Same as `text-to-video`

---

## Job Status

### GET /api/jobs/{job_id}

Get current status of a generation job.

**Response** `JobStatusResponse`:
```json
{
  "job_id": "uuid",
  "status": "processing",
  "job_type": "text_to_video",
  "progress": 45.5,
  "created_at": "2024-01-01T12:00:00Z",
  "result_url": null,
  "thumbnail_url": null,
  "error": null
}
```

**Status Values**:
- `pending` - Queued, not started
- `processing` - Currently generating
- `completed` - Done, video available
- `failed` - Error occurred

---

### WebSocket /ws/jobs/{job_id}

Real-time progress updates via WebSocket.

**Messages** (JSON):
```json
{
  "job_id": "uuid",
  "status": "processing",
  "progress": 45.5,
  "message": "Step 15/30",
  "updated_at": "2024-01-01T12:00:00Z"
}
```

**Connection Flow**:
1. Connect to `ws://localhost:8000/ws/jobs/{job_id}`
2. Receive initial status immediately
3. Receive progress updates as they happen
4. Connection closes when status is `completed` or `failed`

---

## Gallery

### GET /api/gallery

Get paginated list of generated videos.

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| page | int | 1 | Page number |
| per_page | int | 20 | Items per page |

**Response** `GalleryResponse`:
```json
{
  "items": [
    {
      "job_id": "uuid",
      "job_type": "text_to_video",
      "prompt": "A dragon...",
      "video_url": "/outputs/uuid.mp4",
      "thumbnail_url": "/outputs/uuid_thumb.jpg",
      "created_at": "2024-01-01T12:00:00Z",
      "duration_seconds": 4.0
    }
  ],
  "total": 50,
  "page": 1,
  "per_page": 20
}
```

---

## Static Files

### GET /outputs/{filename}

Serve generated videos and thumbnails.

**Examples**:
- `/outputs/abc123.mp4` - Generated video
- `/outputs/abc123_thumb.jpg` - Thumbnail image

---

## Terms

### POST /api/accept-terms

Accept terms of service.

**Response**:
```json
{
  "accepted": true,
  "timestamp": "2024-01-01T12:00:00Z"
}
```
