# ATMOS Phase 3: Application Setup & Architecture

ATMOS (Atmospheric Turbidity Mitigation & Optical Synthesis) is a full-stack research demonstration platform combining:
- **Backend**: FastAPI asynchronous Python service providing evaluation metric querying, 5-panel raster visualization extraction, and live model inference execution.
- **Frontend**: Modern React 18 + TypeScript + Vite + Tailwind CSS web application providing interactive research dashboards, comparative modal lab viewports, and statistical analysis charts.

---

## 1. Running the Backend

From the repository root:
```bash
# Using the project Python virtual environment
.venv_phase4/bin/uvicorn phase3_atmos_application.backend.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at:
- Base API: `http://localhost:8000`
- Interactive Swagger Documentation: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/api/health`

### Key Backend Endpoints

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/api/health` | GET | System status, GPU availability, and artifact verification. |
| `/api/research/summary` | GET | Authoritative aggregate metrics ($N=15$), paired $t$-test ($df=14$), Wilcoxon $p$-values. |
| `/api/research/rois` | GET | List of all 15 test ROIs with individual performance metrics. |
| `/api/research/roi/{roi_id}` | GET | Detailed per-ROI metrics, cloud coverage, temporal gap, and coordinates. |
| `/api/research/roi/{roi_id}/panels` | GET | Metadata for all 5 visualization panels. |
| `/api/research/roi/{roi_id}/image/{type}` | GET | Dynamically rendered RGB/colormap image panel. |
| `/api/research/roi/{roi_id}/band/{type}/{band}`| GET | Single spectral or polarimetric band visualization. |
| `/api/dataset/overview` | GET | Split breakdown across all 82 ROIs (50 train, 10 primary val, 7 sec val, 15 test). |

---

## 2. Running the Frontend

From the `phase3_atmos_application/frontend` directory:
```bash
cd phase3_atmos_application/frontend

# Development server
npm run dev

# Production build
npm run build
```

The frontend will be available at `http://localhost:5173`.

### Key Frontend Views

- `/` - Scientific landing page with project overview, key results, and model architecture.
- `/lab` - Interactive 5-panel comparative imagery lab (Cloudy S2, SAR Composite, Target Clear, E1 Prediction, E2 Prediction, Error Residuals).
- `/overview` - Summary of research problem, multimodal fusion rationale, and key metrics.
- `/evaluation` - Statistical analysis dashboard featuring interactive paired metrics, distribution charts, and significance tests.
- `/dataset` - Geospatial cohort explorer showcasing global ROI distributions and temporal gap statistics.
- `/about` - Provenance, author information, citations, and licenses.

