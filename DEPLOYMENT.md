# VideoFabric — инструкция по развёртыванию

## Требования

- **macOS** (Apple Silicon или Intel) или **Linux** с GPU
- **Python 3.11+**
- **Node.js 18+**
- **Docker** (для Redis)
- **~20 GB** свободного места для AI-моделей

---

## 1. Клонирование и настройка окружения

```bash
git clone git@github.com:Nikita95727/VideoFabric.git
cd VideoFabric

cp .env.example .env
# Отредактируйте .env — добавьте HF_TOKEN для приватных моделей (опционально)
```

---

## 2. Redis

```bash
docker-compose up -d redis
```

Проверка: `docker ps` — Redis на порту 6379.

---

## 3. Backend (FastAPI + Celery)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate   # Linux/macOS
# Windows: venv\Scripts\activate

pip install -r requirements.txt
```

**Скачивание моделей (первый запуск, ~15–20 GB):**

```bash
# Из корня проекта
python download_models.py
```

Модели появятся в `models/`. Без них генерация не работает.

**Запуск API** (терминал 1):

```bash
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

**Запуск Celery Worker** (терминал 2):

```bash
cd backend
source venv/bin/activate
celery -A tasks worker --loglevel=info --concurrency=1
```

---

## 4. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Открыть: **http://localhost:3000**

---

## 5. Быстрый старт через скрипт

```bash
./start.sh
```

Скрипт поднимает Redis, backend и frontend. Celery нужно запускать отдельно (см. выше).

---

## Важные пути

| Путь | Описание |
|------|----------|
| `models/` | AI-модели (SDXL, SVD) — **не в git**, качаются отдельно |
| `outputs/` | Сгенерированные видео |
| `backend/.env` | Секреты бэкенда (если есть) |

---

## Порты

- **3000** — Frontend (Next.js)
- **8000** — Backend API (FastAPI)
- **6379** — Redis (внутри Docker)

---

## Решение типичных проблем

**Redis не подключается** — убедитесь, что `docker-compose up -d redis` выполнен и контейнер запущен.

**Модели не найдены** — выполните `python download_models.py` из корня проекта.

**Генерация идёт очень долго** — на CPU один ролик может занимать 2–4 часа. GPU значительно ускоряет процесс.
