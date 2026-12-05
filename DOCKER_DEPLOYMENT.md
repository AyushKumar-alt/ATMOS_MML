# ATMOS Docker Deployment Guide

This guide details the containerized deployment of **ATMOS** (Multimodal SAR-Optical Fusion for Cloud Removal in Sentinel-2 Satellite Imagery) across Linux environments using Docker and Docker Compose.

---

## 1. System Requirements

### GPU-Accelerated Deployment (Recommended)
- **Host OS:** Linux (Ubuntu 22.04 / 24.04 LTS recommended, x86_64)
- **GPU:** NVIDIA GPU with $\ge 8$ GB VRAM (Ada Lovelace, Ampere, Turing, or Hopper architecture; verified on NVIDIA RTX 4000 Ada Generation, 20 GB VRAM)
- **NVIDIA Driver:** Version $\ge 525.60.13$ (Verified on `595.99.02`)
- **Docker Engine:** Version $\ge 24.0.0$ (Verified on `29.10.0`)
- **Docker Compose:** Version $\ge 2.20.0$ (Verified on `v5.8.0`)
- **NVIDIA Container Toolkit:** Installed and configured (`nvidia-ctk runtime configure --runtime=docker`)

### CPU-Only Deployment (Fallback)
- **Host OS:** Any standard 64-bit Linux distribution
- **CPU:** x86_64 CPU with AVX2 support ($\ge 4$ cores recommended)
- **RAM:** $\ge 8$ GB system RAM
- **Docker Engine & Docker Compose:** Standard installation (no NVIDIA drivers or GPU required)

---

## 2. Architecture Overview

ATMOS is deployed as a coordinated two-tier microservice architecture connected via a private bridge network (`atmos-network`):

```text
[ Browser / Client ]
        │
        ▼ (Port 80 HTTP)
┌─────────────────────────────────────────────────────────┐
│ frontend: atmos-frontend (nginx:1.27-alpine)            │
│ - Serves static React 18 / TypeScript SPA assets        │
│ - Reverse-proxies /api/* upstream                       │
└───────────────────────────┬─────────────────────────────┘
                            │ (Internal HTTP :8000)
                            ▼
┌─────────────────────────────────────────────────────────┐
│ backend: atmos-backend:cpu / atmos-backend:gpu          │
│ (python:3.12-slim-bookworm)                             │
│ - Single Uvicorn ASGI worker (memory safe)              │
│ - FastAPI application & Phase 2 Inference Predictor     │
│ - Pinned PyTorch 2.6.0 (CPU / CUDA 12.4)                │
└───────────────────────────┬─────────────────────────────┘
                            │ (Read-Only & Read-Write Mounts)
                            ▼
┌─────────────────────────────────────────────────────────┐
│ Host Volumes                                            │
│ - ./data/allclear (ro)                                  │
│ - ./artifacts/checkpoints (ro)                          │
│ - ./artifacts/evaluation_results (ro)                   │
│ - ./phase1_research/manifests (ro)                      │
│ - ./phase3_atmos_application/backend/cache/panels (rw)  │
│ - ./results (rw)                                        │
│ - ./docker_test_results (rw)                            │
└─────────────────────────────────────────────────────────┘
```

---

## 3. Deployment Modes

### 3.1 Mode A: Default CPU Deployment (Zero GPU Dependencies)

By default, `compose.yaml` uses the lightweight CPU-only image (`atmos-backend:cpu`, 530 MB) and requires no NVIDIA drivers:

```bash
# Start CPU stack in background
docker compose up -d

# Check service health
docker compose ps

# View backend logs
docker compose logs -f backend
```

Access the application in your browser:
- **Frontend Web UI:** `http://localhost:80/`
- **Backend Health Check:** `http://localhost:8000/api/health` (or `http://localhost:80/api/health`)

---

### 3.2 Mode B: Opt-In GPU-Accelerated Deployment

To leverage NVIDIA GPUs with CUDA 12.4 acceleration, pass the GPU override file `compose.gpu.yaml`:

```bash
# Start GPU-accelerated stack
docker compose -f compose.yaml -f compose.gpu.yaml up -d

# Verify GPU device visibility inside backend container
docker compose exec backend python -c "import torch; print('CUDA available:', torch.cuda.is_available(), '| Device:', torch.cuda.get_device_name(0))"
```

Expected output:
```text
CUDA available: True | Device: NVIDIA RTX 4000 Ada Generation
```

---

### 3.3 Stopping the Services

```bash
# Stop CPU deployment
docker compose down

# Stop GPU deployment
docker compose -f compose.yaml -f compose.gpu.yaml down
```

---

## 4. Configuration & Environment Variables

Copy the template configuration before customizing:

```bash
cp .env.example .env
```

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `FRONTEND_PORT` | `80` | Host port mapped to Nginx web frontend. |
| `BACKEND_PORT` | `8000` | Host port mapped to FastAPI backend API. |
| `ATMOS_DEVICE` | `cpu` (or `cuda`) | Inference device target (`cpu` or `cuda`). |
| `ATMOS_REPO_ROOT` | `/app` | In-container working directory root. |
| `DATA_HOST_PATH` | `./data/allclear` | Host path for 82-ROI research rasters (mounted read-only). |
| `CHECKPOINTS_HOST_PATH` | `./artifacts/checkpoints` | Host path for E1 and E2 model checkpoints (mounted read-only). |
| `EVAL_HOST_PATH` | `./artifacts/evaluation_results` | Host path for evaluation summary JSON and CSVs (mounted read-only). |
| `CACHE_HOST_PATH` | `./phase3_atmos_application/backend/cache/panels` | Host path for dynamic thumbnail cache (mounted read-write). |
| `RESULTS_HOST_PATH` | `./results` | Host directory for inference results (mounted read-write). |
| `DOCKER_TEST_RESULTS_HOST_PATH` | `./docker_test_results` | Host directory for verification inference outputs (mounted read-write). |

---

## 5. Verification & Testing

### 5.1 Run Automated Tests Inside Container

Execute the entire 55-test suite (geospatial, model architectures, contracts, API) inside the running container:

```bash
docker compose exec backend pytest tests/ phase3_atmos_application/backend/tests/
```

### 5.2 Validate API Endpoints

```bash
# 1. Health check
curl -s http://localhost:80/api/health

# 2. Research summary metrics
curl -s http://localhost:80/api/research/summary

# 3. ROI list
curl -s http://localhost:80/api/research/rois

# 4. Detailed ROI metadata (roi206315)
curl -s http://localhost:80/api/research/roi/roi206315

# 5. Image panels (triggers dynamic GeoTIFF rendering)
curl -s http://localhost:80/api/research/roi/roi206315/panels
```

### 5.3 Standalone Inference CLI Inside Container

Run inference on any Sentinel-2 optical raster and Sentinel-1 SAR raster using either CPU or GPU:

```bash
# Run both E1 and E2 models on CPU:
docker compose exec backend python phase2_inference/run_inference.py \
  --input-s2 data/allclear/test/roi206315/roi206315_s2_toa_2022_7_23_median.tif \
  --input-s1 data/allclear/test/roi206315/roi206315_s1_2022_7_22_median.tif \
  --sar-units linear \
  --model both \
  --checkpoint-e1 artifacts/checkpoints/phase14g_e1_optical_only_e1_best.pt \
  --checkpoint-e2 artifacts/checkpoints/phase14g_e2_multimodal_fusion_e2_best.pt \
  --device cpu \
  --save-png \
  --output-dir /app/docker_test_results/cpu_both

# Run on GPU (in GPU deployment):
docker compose exec backend python phase2_inference/run_inference.py \
  --input-s2 data/allclear/test/roi206315/roi206315_s2_toa_2022_7_23_median.tif \
  --input-s1 data/allclear/test/roi206315/roi206315_s1_2022_7_22_median.tif \
  --sar-units linear \
  --model both \
  --checkpoint-e1 artifacts/checkpoints/phase14g_e1_optical_only_e1_best.pt \
  --checkpoint-e2 artifacts/checkpoints/phase14g_e2_multimodal_fusion_e2_best.pt \
  --device cuda \
  --save-png \
  --output-dir /app/docker_test_results/gpu_both
```

Outputs generated:
- `atmos_e1_reconstructed_reflectance.tif` (13-band Float32 Sentinel-2 L1C surface reflectance)
- `atmos_e1_reconstructed_preview.png` (3-band True Color RGB visualization)
- `atmos_e2_reconstructed_reflectance.tif` (13-band Float32 multimodal fusion output)
- `atmos_e2_reconstructed_preview.png` (3-band True Color RGB visualization)
- `inference_metadata.json` (Full execution metadata, tiling configuration, and inference duration)

---

## 6. Troubleshooting

### Port 80 or Port 8000 Already in Use
If another service occupies port 80 or 8000:
1. Edit `.env` to set alternative ports (e.g. `FRONTEND_PORT=8080`, `BACKEND_PORT=8001`).
2. Re-launch: `docker compose up -d`.

### Permission Denied on Docker Socket
If running without `sudo` produces `permission denied while trying to connect to the Docker daemon socket`:
1. Verify user is in the `docker` group: `groups`
2. If newly added, refresh group session: `newgrp docker` (or `sg docker -c "docker compose up -d"`)

### NVIDIA GPU Not Detected
If `CUDA available: False` appears in the GPU deployment:
1. Verify `nvidia-smi` works on the host machine.
2. Verify Docker GPU passthrough: `docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi`.
3. Ensure you used the GPU override: `docker compose -f compose.yaml -f compose.gpu.yaml up -d`.

