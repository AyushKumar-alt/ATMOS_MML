# ATMOS: Multimodal SAR-Optical Fusion for Cloud Removal in Sentinel-2 Satellite Imagery

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/downloads/)
[![PyTorch 2.6](https://img.shields.io/badge/PyTorch-2.6%2Bcu124-EE4C2C.svg)](https://pytorch.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-61DAFB.svg)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](DOCKER_DEPLOYMENT.md)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc/4.0/)

**ATMOS** (*All-Weather Multimodal SAR-Optical Optical Reconstruction System*) is an end-to-end research and production framework for reconstructing cloud-obscured Sentinel-2 multispectral satellite imagery (13 spectral bands) by fusing cloudy optical observations with cloud-penetrating Sentinel-1 C-band Synthetic Aperture Radar (SAR) dual-polarization backscatter (`VV` and `VH`).

> **Central Research Question:** *Does incorporating Sentinel-1 SAR information improve the reconstruction of cloud-obscured Sentinel-2 optical imagery compared with an optical-only deep-learning baseline under strict parameter parity?*

---

## 1. End-to-End Methodology & Pipeline

ATMOS bridges controlled scientific experimentation (Phase 1), large-scene geospatial inference (Phase 2), and interactive full-stack deployment (Phase 3):

![ATMOS Research and Production Pipeline](artifacts/report/figures/fig1_research_and_production_pipeline.png)

---

## 2. Model Architectures & Parameter Parity

To isolate the pure informational contribution of Sentinel-1 SAR backscatter without confounding capacity differences, both models share an identical 4-level U-Net encoder-decoder backbone (`1,957,037` parameters) with Group Normalization:

| Model | Input Modalities | Front-End Projection | Shared U-Net Backbone | Total Parameters | Parameter Delta |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **E1: Optical-Only Baseline** (`OpticalOnlyUNet`) | 13 Sentinel-2 bands | `13 → 32` (`3,808` params) | `1,957,037` | **1,960,845** | Baseline |
| **E2: Multimodal Early Fusion** (`MultimodalFusionUNet`) | 13 Sentinel-2 + 2 Sentinel-1 SAR (`VV`, `VH`) | `opt_proj (13→16)` + `sar_proj (2→16)` + `fusion (32→32)` (`11,504` params) | `1,957,037` | **1,968,541** | **+7,696 (+0.39%)** |

![E1 vs E2 Deep Learning Architectures](artifacts/report/figures/fig2_deep_learning_architectures_e1_e2.png)

For a detailed explanation of the early-fusion mechanism, feature extraction, and U-Net skip connections, see [ARCHITECTURE_AND_FUSION_METHODOLOGY.md](ARCHITECTURE_AND_FUSION_METHODOLOGY.md).

---

## 3. Dataset & Geospatial Benchmark

ATMOS is trained and evaluated on a curated, audited subset of the global **AllClear** benchmark:
- **Cohort Size:** **82 distinct Regions of Interest (ROIs)** comprising **410 GeoTIFF rasters** (5 co-registered products per ROI: cloudy Sentinel-2, Sentinel-1 SAR, clear Sentinel-2 target, input cloud/shadow mask, target mask).
- **Spatial Harmonization:** Every raster is exactly **$256 \times 256$ pixels** on a uniform **$10.0\text{ m}$** Ground Sampling Distance (GSD), representing a cumulative nominal footprint of **$537.4\text{ km}^2$** ($6.5536\text{ km}^2$ per ROI).
- **Leakage-Free ROI Splitting:**
  - **Training:** 50 ROIs (250 GeoTIFFs)
  - **Primary Validation:** 10 ROIs (50 GeoTIFFs)
  - **Secondary Validation:** 7 ROIs (35 GeoTIFFs)
  - **Held-Out Test Set:** 15 ROIs (75 GeoTIFFs; cloud coverage ranging from `0.0%` to `100.0%`, mean `67.0%`)

---

## 4. Quantitative Results & Statistical Hypothesis Testing

Both models were evaluated across the identical **15 held-out test ROIs** strictly on valid ground pixels (`981,804` valid pixels per band; `12,763,452` multispectral elements). Family-wise error rate across the $K = 4$ primary comparisons is controlled via **Bonferroni correction** ($\alpha' = 0.05 / 4 = \mathbf{0.0125}$).

| Metric | Direction | E1: Optical-Only (Mean ± Std) | E2: SAR-Optical Fusion (Mean ± Std) | Absolute Delta ($\Delta$) | Relative Change | Exact Paired $t$-test ($df=14$) | Wilcoxon Signed-Rank | Bonferroni Significant ($\alpha' = 0.0125$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Masked SSIM** | Higher ($\uparrow$) | $0.7842 \pm 0.0911$ | **$0.8240 \pm 0.0730$** | **$+0.0398$** | **$+5.07\%$** | **$t = 3.7626, p = 0.002101$** | **$W = 8.0, p = 0.001526$** | **Yes (Significant)** |
| **Masked PSNR (dB)** | Higher ($\uparrow$) | $26.56 \pm 3.30$ | **$27.73 \pm 3.46$** | $+1.17\text{ dB}$ | $+4.40\%$ | $t = 1.7419, p = 0.1034$ | $W = 29.0, p = 0.0833$ | Directional Trend |
| **Masked L1 (MAE)** | Lower ($\downarrow$) | $0.0369 \pm 0.0144$ | **$0.0325 \pm 0.0123$** | $-0.0044$ | $-11.90\%$ | $t = -1.2754, p = 0.2229$ | $W = 41.0, p = 0.3028$ | Directional Trend |
| **Masked MSE** | Lower ($\downarrow$) | $0.00288 \pm 0.00222$ | **$0.00217 \pm 0.00147$** | $-0.00071$ | $-24.59\%$ | $t = -1.3976, p = 0.1840$ | $W = 41.0, p = 0.3028$ | Directional Trend |
| *RGB PSNR (Diag.)* | Higher ($\uparrow$) | $30.75 \pm 2.58$ | $31.47 \pm 4.21$ | $+0.73\text{ dB}$ | $+2.36\%$ | $p = 0.3586$ | $p = 0.4887$ | Diagnostic |
| *RGB SSIM (Diag.)* | Higher ($\uparrow$) | $0.8734 \pm 0.0933$ | $0.8779 \pm 0.1081$ | $+0.0045$ | $+0.51\%$ | $p = 0.6361$ | $p = 0.4887$ | Diagnostic |

<p align="center">
  <img src="artifacts/report/figures/fig4_primary_metric_comparison_15_rois.png" alt="Primary Metric Comparison Across 15 Test ROIs" width="100%" />
</p>

<p align="center">
  <img src="artifacts/report/figures/fig6_paired_hypothesis_testing_bonferroni.png" alt="Paired Statistical Hypothesis Testing and Bonferroni Control" width="85%" />
</p>

**Key Finding:** Under strict parameter parity, Sentinel-1 SAR fusion (**E2**) produces a statistically significant **$+5.07\%$** gain in Masked SSIM ($p = 0.002101 < 0.0125$), recovering sharp crop boundaries, coastlines, and road networks even under severe (`90.4%`) and complete (`100%`) cloud cover, alongside consistent directional improvements in PSNR, L1, and MSE.

---

## 5. Qualitative Reconstruction Across Cloud Regimes

![Qualitative Reconstruction Comparisons](artifacts/report/figures/fig7_qualitative_reconstruction_comparisons.png)

---

## 6. Phase 2: Production Inference & Sliding-Window Tiling

To scale beyond fixed $256 \times 256$ research tiles to arbitrarily large satellite GeoTIFF scenes, Phase 2 implements a **sliding-window inference engine** ($256 \times 256$ window, $128\text{ px}$ stride / $50\%$ overlap) with **2D Hann window blending**, eliminating tile seam artifacts while preserving native CRS and affine transforms.

![Phase 2 Production Inference Pipeline](artifacts/report/figures/fig8_production_inference_and_tiling_pipeline.png)

---

## 7. Repository Structure

```text
ATMOS/
├── README.md                                 # Project overview & quick start
├── ATMOS_Research_Report.md                  # Complete 10-chapter academic research report
├── ARCHITECTURE_AND_FUSION_METHODOLOGY.md    # Deep-dive on SAR-optical early fusion & feature extraction
├── DOCKER_DEPLOYMENT.md                      # Docker & GPU deployment guide
├── requirements.txt                          # Python dependencies
├── compose.yaml / compose.gpu.yaml           # Multi-container CPU & CUDA 12.4 Docker orchestration
├── start_atmos.bat / start_atmos.ps1         # Windows one-click full-stack launchers
│
├── phase1_research/                          # Phase 1: Research, Training & Evaluation
│   ├── configs/                              # Authoritative YAML training configs (E1, E2)
│   ├── data_pipeline/                        # AllClear manifest loader & preprocessing
│   ├── models/                               # Pure PyTorch E1 & E2 U-Net architectures (unet.py)
│   ├── training/                             # Masked L1 loss, metrics, engine & train.py CLI
│   ├── evaluation/                           # Paired evaluation & Bonferroni statistical testing
│   ├── manifests/                            # Train (50), Prim Val (10), Sec Val (7), Test (15)
│   └── documentation/                        # Dataset & methodology notes
│
├── phase2_inference/                         # Phase 2: Production Inference & Geospatial CLI
│   ├── run_inference.py                      # Standalone end-to-end GeoTIFF inference CLI
│   ├── preprocessing/                        # Optical DN scaling, SAR dB normalization & CRS alignment
│   ├── inference/                            # Sliding-window tiler & 2D Hann overlap predictor
│   ├── geospatial/                           # Rasterio GeoTIFF I/O & RGB PNG quick-look export
│   └── documentation/                        # Inference pipeline guide
│
├── phase3_atmos_application/                 # Phase 3: Full-Stack Web Application
│   ├── backend/                              # FastAPI asynchronous REST API (port 8008)
│   ├── frontend/                             # React 18 + TypeScript + Vite + Tailwind CSS UI
│   └── documentation/                        # Web application architecture guide
│
├── data/allclear/                            # Curated AllClear Benchmark Rasters (82 ROIs, 410 GeoTIFFs)
├── artifacts/
│   ├── checkpoints/                          # Trained E1 & E2 PyTorch weights (.pt)
│   ├── evaluation_results/                   # evaluation_summary.json & per_roi_metrics.csv
│   ├── visualizations/                       # Per-ROI comparison panels & metric plots
│   └── report/                               # Final PDF, DOCX, Markdown & high-res figures
│
└── tests/                                    # Unit & integration test suite (pytest)
```

---

## 8. Quick Start

### Option A: Docker Deployment (Recommended)
See [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) for full details.

```bash
# CPU-compatible deployment
docker compose up -d

# NVIDIA GPU-accelerated deployment (CUDA 12.4)
docker compose -f compose.yaml -f compose.gpu.yaml up -d
```

### Option B: Local Environment Setup
```bash
# 1. Create and activate Python 3.12 virtual environment
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

# 2. Install PyTorch (CUDA 12.4) and project dependencies
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
pip install -r requirements.txt
```

### Option C: Run the Full-Stack Web App (Windows / Local)
On Windows, double-click [start_atmos.bat](start_atmos.bat) (or run `.\start_atmos.ps1`), or start both services manually:

```bash
# Terminal 1: Start FastAPI backend (port 8008)
python -m uvicorn phase3_atmos_application.backend.main:app --host 127.0.0.1 --port 8008 --reload

# Terminal 2: Start React + Vite frontend (port 5173)
cd phase3_atmos_application/frontend
npm install
npm run dev
```

### Run Standalone Production Inference (`phase2_inference`)
```bash
python phase2_inference/run_inference.py \
  --input-s2 data/allclear/test/roi206315/roi206315_s2_toa_2022_7_23_median.tif \
  --input-s1 data/allclear/test/roi206315/roi206315_s1_2022_7_22_median.tif \
  --sar-units db \
  --model both \
  --output-dir results/my_inference \
  --save-png \
  --export-dn
```

### Reproduce Evaluation & Run Tests
```bash
# Reproduce paired evaluation on the 15-ROI test cohort
python phase1_research/evaluation/evaluate.py \
  --checkpoint-e1 artifacts/checkpoints/phase14g_e1_optical_only_e1_best.pt \
  --checkpoint-e2 artifacts/checkpoints/phase14g_e2_multimodal_fusion_e2_best.pt \
  --manifest phase1_research/manifests/test_manifest.json \
  --split test \
  --output-dir results/evaluation_run \
  --save-visualizations

# Run automated test suite
pytest
```

---

## 9. Academic Reports & Documentation

- **Project Report (PDF):** [artifacts/report/ATMOS_Project_Report.pdf](artifacts/report/ATMOS_Project_Report.pdf)
- **Full Research Report (Markdown):** [ATMOS_Research_Report.md](ATMOS_Research_Report.md)
- **Architecture & Fusion Deep Dive:** [ARCHITECTURE_AND_FUSION_METHODOLOGY.md](ARCHITECTURE_AND_FUSION_METHODOLOGY.md)
- **Docker & GPU Deployment Guide:** [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md)

---

## 10. Scientific Requirements & License

1. **Multispectral Integrity:** Sentinel-2 inputs must provide all 13 spectral bands; synthesizing missing bands from 3-channel RGB is not supported.
2. **Explicit SAR Units:** Sentinel-1 SAR inputs must explicitly declare their radiometric scale (`linear` or `db`).
3. **Dataset License:** AllClear satellite imagery is governed by **Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)**; commercial use of raw or processed AllClear imagery is prohibited.
