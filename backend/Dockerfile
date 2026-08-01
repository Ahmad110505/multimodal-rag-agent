# --- Stage 1: Build & Python Dependencies ---
FROM python:3.10-slim AS builder

WORKDIR /app

# Install system build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# --- Stage 2: Final Runtime Image ---
FROM python:3.10-slim

WORKDIR /app

# Copy installed python dependencies from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# Copy application source code & documentation library
COPY backend ./backend

EXPOSE 8000

ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "backend.app.main"]
