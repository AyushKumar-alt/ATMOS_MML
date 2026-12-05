# syntax=docker/dockerfile:1
# ATMOS Backend Dockerfile
# Supports multi-architecture & dual backend (CPU default, NVIDIA CUDA cu124 opt-in)

# -----------------------------------------------------------------------------
# Stage 1: Build virtual environment with pinned dependencies
# -----------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS builder

# Prevent interactive prompts during package installation
ENV DEBIAN_FRONTEND=noninteractive

# Install minimal build tools for wheels that require compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create dedicated virtual environment
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Upgrade pip and wheel
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# Build argument for PyTorch backend: "cpu" (default) or "cu124"
ARG TORCH_BACKEND=cpu

# Install exact pinned PyTorch and torchvision matching target backend
RUN if [ "$TORCH_BACKEND" = "cu124" ]; then \
        echo "Installing CUDA 12.4 PyTorch 2.6.0 wheels..." && \
        pip install --no-cache-dir \
            torch==2.6.0+cu124 \
            torchvision==0.21.0+cu124 \
            --index-url https://download.pytorch.org/whl/cu124 ; \
    else \
        echo "Installing CPU-only PyTorch 2.6.0 wheels..." && \
        pip install --no-cache-dir \
            torch==2.6.0+cpu \
            torchvision==0.21.0+cpu \
            --index-url https://download.pytorch.org/whl/cpu ; \
    fi

# Install remaining ATMOS backend requirements
RUN pip install --no-cache-dir \
    "numpy>=1.26.0,<2.0.0" \
    "rasterio>=1.3.9" \
    "kornia>=0.7.2" \
    "matplotlib>=3.8.0" \
    "pyyaml>=6.0.1" \
    "pandas>=2.2.0" \
    "Pillow>=10.2.0" \
    "fastapi>=0.110.0" \
    "uvicorn[standard]>=0.28.0" \
    "pydantic>=2.6.0" \
    "python-multipart>=0.0.9" \
    "pytest>=8.0.0" \
    "httpx>=0.27.0"

# -----------------------------------------------------------------------------
# Stage 2: Minimal runtime image
# -----------------------------------------------------------------------------
FROM python:3.12-slim-bookworm AS runtime

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app" \
    ATMOS_REPO_ROOT="/app"

# Install runtime shared libraries required by PyTorch, Rasterio/GDAL, OpenCV/Kornia
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libgl1 \
    libglib2.0-0 \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy pre-built virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv

# Create non-root application user
RUN useradd -u 1000 -m -s /bin/bash atmos

# Set working directory
WORKDIR /app

# Copy application codebase
COPY --chown=atmos:atmos . /app

# Ensure writable directories exist for cache and test results
RUN mkdir -p /app/phase3_atmos_application/backend/cache/panels /app/results /app/docker_test_results \
    && chown -R atmos:atmos /app/phase3_atmos_application/backend/cache /app/results /app/docker_test_results

# Switch to non-root user
USER atmos

# Expose backend port
EXPOSE 8000

# Healthcheck testing FastAPI /api/health
HEALTHCHECK --interval=15s --timeout=5s --start-period=15s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')" || exit 1

# Start Uvicorn with strictly 1 worker for GPU memory safety and predictability
CMD ["uvicorn", "phase3_atmos_application.backend.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]

