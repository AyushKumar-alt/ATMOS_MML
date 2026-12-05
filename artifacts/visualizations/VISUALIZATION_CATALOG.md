# ATMOS: Complete Research Visualization Suite & Catalog
**Project:** Multimodal SAR-Optical Fusion for Cloud Removal in Sentinel-2 Satellite Imagery  
**Experimental Benchmark:** Phase 14G  
**Authoritative Date:** November 2026  
**Catalog Path:** `artifacts/visualizations/VISUALIZATION_CATALOG.md`

---

## 1. Executive Overview

This catalog provides an authoritative, publication-quality research visualization suite for the **ATMOS** framework. ATMOS investigates whether augmenting cloud-obscured Sentinel-2 multispectral optical imagery with cloud-penetrating Sentinel-1 Synthetic Aperture Radar (SAR) backscatter improves optical scene reconstruction.

The suite comprises **16 distinct figures** across four functional categories (Architecture, Methodology, Quantitative Results, and Qualitative Reconstructions) totaling **38 output files** (16 PNGs at 300 DPI and 3 vector SVGs across dual mirrored output directories). All visualizations are derived exclusively from verified repository artifacts, authoritative checkpoints (`phase14g_e1_optical_only_e1_best.pt`, `phase14g_e2_multimodal_fusion_e2_best.pt`), the AllClear benchmark dataset manifests, and exact evaluation data (`per_roi_metrics.csv` and `evaluation_summary.json`).

---

## 2. Recommended Presentation & Report Roadmap

### 2.1 Research Report Figure Sequence (Manuscript Layout)

| Order | Figure File | Title | Recommended Manuscript Section |
|:---:|:---|:---|:---|
| **Fig. 1** | `architecture/atmos_complete_research_pipeline.png` | Complete End-to-End ATMOS Research Pipeline | Section 1 / Section 3 (Introduction / System Architecture) |
| **Fig. 2** | `methodology/dataset_and_roi_split.png` | Dataset Provenance, Splits & Storage Distribution | Section 3.1 (Dataset Composition & Cohort Splitting) |
| **Fig. 3** | `methodology/preprocessing_pipeline.png` | Dual-Sensor Preprocessing & Tensor Contract | Section 3.2 (Radiometric Preprocessing & Normalization) |
| **Fig. 4** | `architecture/model_architecture_e1_e2.png` | Architectural Parity: E1 Baseline vs E2 Multimodal Fusion | Section 3.3 (Model Architectures & Parameter Budget) |
| **Fig. 5** | `methodology/evaluation_methodology.png` | Mask-Restricted Evaluation & Hypothesis Testing Protocol | Section 3.4 (Evaluation Protocol & Statistical Controls) |
| **Fig. 6** | `quantitative/test_cloud_coverage_distribution.png` | Test Cohort Cloud Coverage Distribution | Section 4.1 (Evaluation Cohort Characteristics) |
| **Fig. 7** | `quantitative/metric_comparison.png` | Primary Metric Comparison (L1, MSE, PSNR, SSIM) | Section 4.2 (Macro-Average Quantitative Findings) |
| **Fig. 8** | `quantitative/metric_improvement_percentage.png` | Relative Error Reductions vs Absolute Metric Deltas | Section 4.2 (Multimodal Gain Analysis) |
| **Fig. 9** | `quantitative/statistical_significance.png` | Paired Hypothesis Tests & Bonferroni Significance Audit | Section 4.3 (Statistical Significance & Multiple Testing) |
| **Fig. 10**| `quantitative/model_parameter_comparison.png` | Architectural Complexity & Parameter Overhead Audit | Section 4.4 (Computational Complexity & Efficiency) |
| **Fig. 11**| `quantitative/per_roi_model_comparison.png` | Per-ROI Paired Metric Comparison Across All 15 Test ROIs | Section 4.5 (Per-Scene Variance & Failure Analysis) |
| **Fig. 12**| `qualitative/representative_reconstruction_comparison.png` | Representative Qualitative Comparison Across 4 Regimes | Section 5.1 (Visual Reconstruction Analysis) |
| **Fig. 13**| `qualitative/low_cloud_coverage_comparison.png` | Qualitative Evaluation: Low Cloud Coverage & Clear Baseline | Section 5.2 (Low Cloud & Baseline Preservation) |
| **Fig. 14**| `qualitative/moderate_cloud_coverage_comparison.png` | Qualitative Evaluation: Moderate Cloud Coverage Regime | Section 5.3 (Moderate Cloud & Terrain Synthesis) |
| **Fig. 15**| `qualitative/high_cloud_coverage_comparison.png` | Qualitative Evaluation: Heavy Overcast & Challenge Scenes | Section 5.4 (Overcast Reconstruction & Microwave Limits) |
| **Fig. 16**| `architecture/phase2_inference_pipeline.png` | Phase 2 Production Geospatial Tiling & Blending Pipeline | Section 6 (Inference Engine & Deployment Framework) |

---

### 2.2 PowerPoint Presentation Slide Sequence (12-Slide Deck)

| Slide | Visual Asset | Slide Focus & Talking Points |
|:---:|:---|:---|
| **Slide 2** | `architecture/atmos_complete_research_pipeline.png` | **Research Overview**: End-to-end framework from AllClear data to deployment. |
| **Slide 3** | `methodology/dataset_and_roi_split.png` | **Data Provenance**: 82 ROIs, 410 rasters, 4 disjoint cohorts, revisit intervals. |
| **Slide 4** | `methodology/preprocessing_pipeline.png` | **Sensor Preprocessing**: Optical DN/10000, SAR dB clipping, target-valid masking. |
| **Slide 5** | `architecture/model_architecture_e1_e2.png` | **Network Parity**: Shared 1.96M U-Net backbone; E2 adds only +0.39% parameters. |
| **Slide 6** | `quantitative/metric_comparison.png` | **Quantitative Results**: E2 outperforms E1 across all 4 primary metrics. |
| **Slide 7** | `quantitative/metric_improvement_percentage.png` | **Relative Gains**: -24.6% MSE, -11.9% L1, +1.17 dB PSNR, +0.0398 SSIM. |
| **Slide 8** | `quantitative/statistical_significance.png` | **Statistical Rigor**: Bonferroni audit proves SSIM is the sole significant metric ($p=0.0021$). |
| **Slide 9** | `qualitative/representative_reconstruction_comparison.png` | **Visual Evidence**: Multi-regime comparison (Low, Moderate, Overcast, Challenge). |
| **Slide 10**| `qualitative/high_cloud_coverage_comparison.png` | **Overcast Deep-Dive**: How SAR backscatter recovers surface edges under 100% cloud. |
| **Slide 11**| `quantitative/per_roi_model_comparison.png` | **Variance & Physics**: Why SAR helps structure but cannot measure optical color. |
| **Slide 12**| `architecture/phase2_inference_pipeline.png` | **Real-World Deployment**: Sliding-window 2D Hann blending, GeoTIFF I/O, Web App. |

---

## 3. Detailed Catalog of Visualizations

### 3.1 Architecture Diagrams (`architecture/`)

#### 1. Complete ATMOS Research Pipeline
- **Files:**  
  `architecture/atmos_complete_research_pipeline.png` (5760 × 3210 px, 300 DPI)  
  `architecture/atmos_complete_research_pipeline.svg` (Scalable Vector Graphic)
- **Title:** ATMOS: Multimodal SAR-Optical Research & Production Pipeline
- **Type:** Architectural Flowchart
- **Data Source:** Project README, `RESEARCH_METHODOLOGY.md`, Phase 14G configs, `run_inference.py`, FastAPI backend.
- **What it Communicates:** The complete scientific and software journey of ATMOS divided into seven clear, logical pillars:
  - **A. Provenance & Acquisition:** AllClear benchmark (Zhou et al., NeurIPS 2024), 82 ROIs, 410 GeoTIFFs, 10m GSD, 2.56 km ground footprint, 5 rasters/ROI.
  - **B. Dataset Partitioning:** 50 Train, 10 Primary Val (early stopping), 7 Secondary Val (generalization), 15 Test Evaluation Cohort.
  - **C. Preprocessing & Alignment:** Optical [0, 10000] scaling, SAR dB clipping (VV [-25, 0], VH [-32.5, 0]), CRS grid alignment.
  - **D. Neural Architectures:** Parity U-Net backbone (1,957,037 params), E1 baseline (1,960,845 params), E2 fusion (1,968,541 params; +0.39% overhead).
  - **E. Training & Checkpoints:** Mask-aware L1 loss, early stopping on primary val, E1 best Epoch 52, E2 best Epoch 73.
  - **F. Evaluation & Statistics:** 15 test ROIs, target-valid masking (981,804 valid pixels), paired t-tests, Bonferroni threshold $\alpha'=0.0125$.
  - **G. Production Application:** Phase 2 CLI with sliding-window Hann tiling, Phase 3 FastAPI + React Web demonstrator.
- **Recommended Placement:** Report Section 1 (Executive Summary) or Section 3 (System Architecture); Presentation Slide 2.
- **Limitations & Scientific Caveat:** Test cohort evaluated after checkpoint freezing at Epoch 52/73; must be transparently described as the verified frozen evaluation benchmark.

#### 2. Model Architecture Comparison (E1 vs E2)
- **Files:**  
  `architecture/model_architecture_e1_e2.png` (5460 × 3360 px, 300 DPI)  
  `architecture/model_architecture_e1_e2.svg` (Scalable Vector Graphic)
- **Title:** ATMOS Deep Learning Architectures: E1 (Optical-Only) vs E2 (Multimodal SAR-Optical Fusion)
- **Type:** Architectural Schematic
- **Data Source:** `ATMOS/phase1_research/models/unet.py` (verified via PyTorch layer inspection).
- **What it Communicates:** Strict layer-by-layer architectural parity between E1 and E2:
  - **Shared Backbone:** Identical 4-level U-Net backbone comprising 1,957,037 parameters:
    - Encoder: `enc1` (32 ch, 18,560 p), `enc2` (64 ch, 55,552 p), `enc3` (128 ch, 221,696 p), `bottleneck` (256 ch, 885,760 p).
    - Decoder: `dec3` (128 ch, 590,336 p), `dec2` (64 ch, 147,712 p), `dec1` (32 ch, 36,992 p), `final_conv` (13 ch, 429 p).
    - Bilinear upsampling with skip concatenations (384 ch, 192 ch, 96 ch).
  - **E1 Input Projection:** `Conv2d(13→32, k=3)` + `GroupNorm(4, 32)` + `ReLU` = 3,808 parameters. Total E1: 1,960,845 parameters.
  - **E2 Modality Projections & Early Fusion:**
    - `opt_proj`: `Conv2d(13→16, k=3)` + `GN(4, 16)` = 1,904 parameters.
    - `sar_proj`: `Conv2d(2→16, k=3)` + `GN(4, 16)` = 320 parameters.
    - Concatenation: $[B, 16] + [B, 16] = [B, 32]$.
    - `fusion`: `Conv2d(32→32, k=3)` + `GN(4, 32)` = 9,280 parameters.
    - Total E2: 1,968,541 parameters.
  - **Delta:** Exactly +7,696 parameters (+0.3925% complexity increase). Demonstrates that performance differences stem from SAR multimodal information rather than unequal network capacity.
- **Recommended Placement:** Report Section 3.3 (Model Architectures); Presentation Slide 5.

#### 3. Phase 2 Inference Pipeline
- **Files:**  
  `architecture/phase2_inference_pipeline.png` (5460 × 2910 px, 300 DPI)  
  `architecture/phase2_inference_pipeline.svg` (Scalable Vector Graphic)
- **Title:** ATMOS Phase 2: Production Inference & Geospatial Tiling Pipeline
- **Type:** Engineering Workflow
- **Data Source:** `ATMOS/phase2_inference/run_inference.py`, `tiler.py`, `predictor.py`, `alignment.py`, `io.py`.
- **What it Communicates:** The complete pipeline for executing cloud removal on arbitrary-sized satellite rasters:
  - Stage 1: Geospatial Ingestion (validates 13 optical bands, 2 SAR polarizations, CRS, bounds).
  - Stage 2: Normalization & Preprocessing (optical DN/10000, SAR linear-to-dB conversion, independent VV/VH clipping).
  - Stage 3: Sliding-Window Tiling (256 × 256 tiles, 50% stride 128, 2D Hann cosine bell weighting window $w(x, y) = \sin^2 \cdot \sin^2$).
  - Stage 4: Overlap Blending & GeoTIFF Export (normalizes weighted accumulator, eliminates boundary seams, preserves CRS & Affine metadata, exports 13-band Float32 / UInt16 GeoTIFFs and true-color RGB previews).
- **Recommended Placement:** Report Section 6 (Inference & Production Deployment); Presentation Slide 12.

---

### 3.2 Methodology Diagrams (`methodology/`)

#### 4. Dataset and ROI Split Distribution
- **File:** `methodology/dataset_and_roi_split.png` (4860 × 2910 px, 300 DPI)
- **Title:** ATMOS Dataset Partitioning & Storage Architecture
- **Type:** Methodology Diagram
- **Data Source:** `RESEARCH_METHODOLOGY.md`, train/val/test JSON manifests.
- **What it Communicates:**
  - 82 ROIs partitioned across 4 disjoint splits: Training (50 ROIs / 61.0%), Primary Val (10 ROIs / 12.2%), Secondary Val (7 ROIs / 8.5%), Evaluation Cohort (15 ROIs / 18.3%).
  - Physical storage across two repository folders: `data/phase13/` (50 ROIs) and `data/phase14/expanded/` (32 ROIs).
  - Temporal revisit gap characteristics: Train median 5.0d (26% > 5d); Primary Val median 20.0d (90% > 5d, up to 50d in `roi177236`); Secondary Val median 5.0d (0% > 5d); Test median 5.0d (mean 4.60d).
  - Reference directionality: 35 ROIs (42.7%) antecedent vs 47 ROIs (57.3%) subsequent.
- **Recommended Placement:** Report Section 3.1 (Dataset Composition); Presentation Slide 3.

#### 5. Dual-Sensor Preprocessing Pipeline
- **File:** `methodology/preprocessing_pipeline.png` (4860 × 3060 px, 300 DPI)
- **Title:** ATMOS Dual-Sensor Preprocessing & Tensor Contract Pipeline
- **Type:** Data Pipeline Diagram
- **Data Source:** `ATMOS/phase1_research/data_pipeline/dataset.py`, `optical.py`, `sar.py`.
- **What it Communicates:**
  - Optical normalization: $\text{norm\_opt} = \text{clip}(DN, 0, 10000) / 10000.0 \in [0.0, 1.0]$ across all 13 bands.
  - SAR normalization: VV clipped $[-25.0, 0.0]\text{ dB} \to [0.0, 1.0]$; VH clipped $[-32.5, 0.0]\text{ dB} \to [0.0, 1.0]$.
  - Quality mask construction: $M_{\text{cloud}} = (\text{input\_clouds\_30} > 0)$ and $M_{\text{target\_valid}} = (\text{target\_clouds\_30} = 0) \land (\text{target\_shadows\_thres\_30} = 0) \land \text{isfinite}$.
  - PyTorch DataLoader tensor shapes: Optical $[13, 256, 256]$, SAR $[2, 256, 256]$, Target $[13, 256, 256]$, Masks $[1, 256, 256]$.
- **Recommended Placement:** Report Section 3.2 (Preprocessing Pipeline); Presentation Slide 4.

#### 6. Evaluation Methodology & Hypothesis Testing
- **File:** `methodology/evaluation_methodology.png` (4860 × 2910 px, 300 DPI)
- **Title:** ATMOS Quantitative Evaluation & Statistical Testing Protocol
- **Type:** Scientific Methodology Diagram
- **Data Source:** `ATMOS/phase1_research/evaluation/evaluate.py`, `RESEARCH_METHODOLOGY.md`.
- **What it Communicates:**
  - 5-step evaluation protocol: Valid domain filtering (981,804 valid spatial pixels across 15 test ROIs) $\to$ Primary metric formulation (Masked L1, MSE, PSNR, SSIM) $\to$ Per-ROI paired aggregation $\to$ Statistical testing (Exact paired Student's t-test $df=14$ and Wilcoxon signed-rank) $\to$ Multiple testing control (Bonferroni $\alpha' = 0.05 / 4 = 0.0125$).
  - Explains the target-valid masking rationale: evaluating the full unclouded target scene ensures models are penalized for introducing artifacts or radiometric distortion into cloud-free terrain.
- **Recommended Placement:** Report Section 3.4 (Evaluation Protocol); Presentation Slide 8.

---

### 3.3 Quantitative Research Graphs (`quantitative/`)

#### 7. Primary Metric Comparison
- **File:** `quantitative/metric_comparison.png` (4763 × 1376 px, 300 DPI)
- **Title:** Primary Metric Comparison on Authoritative 15-ROI Test Cohort
- **Type:** Quantitative Grouped Plot (4 Panels with Individual Y-Axes)
- **Data Source:** `ATMOS/artifacts/evaluation_results/evaluation_summary.json`, `per_roi_metrics.csv`.
- **What it Communicates:** Direct comparison between E1 (Optical-Only) and E2 (Multimodal Fusion) across the four primary metrics with individual y-axes, unit specifications, mean values, standard deviations, and paired scatter points:
  - **Masked L1 Loss:** E1 = $0.0369 \pm 0.0144$ vs E2 = $0.0325 \pm 0.0123$ (Lower is better).
  - **Masked MSE:** E1 = $0.002883 \pm 0.002216$ vs E2 = $0.002174 \pm 0.001471$ (Lower is better).
  - **Masked PSNR:** E1 = $26.56 \pm 3.30\text{ dB}$ vs E2 = $27.73 \pm 3.46\text{ dB}$ (Higher is better).
  - **Masked SSIM:** E1 = $0.7842 \pm 0.0911$ vs E2 = $0.8240 \pm 0.0730$ (Higher is better, $p < 0.0125$).
- **Recommended Placement:** Report Section 4.2 (Quantitative Results); Presentation Slide 6.

#### 8. Metric Improvement Percentage & Absolute Deltas
- **File:** `quantitative/metric_improvement_percentage.png` (4166 × 1697 px, 300 DPI)
- **Title:** ATMOS Quantitative Gain Summary: Relative Reductions vs Absolute Physical Metric Deltas
- **Type:** Quantitative Dual-Panel Chart
- **Data Source:** `evaluation_summary.json`, `per_roi_metrics.csv`.
- **What it Communicates:**
  - Panel 1 (Left): Relative percentage gains: MSE reduction **24.59%**, L1 reduction **11.90%**, SSIM gain **5.07%**, PSNR gain **4.40%**, RGB PSNR gain **2.36%**, RGB SSIM gain **0.51%**.
  - Panel 2 (Right): Executive card breakdown clearly separating relative percentages from absolute physical deltas: $\Delta\text{SSIM} = +0.0398$, $\Delta\text{PSNR} = +1.17\text{ dB}$, $\Delta\text{L1} = -0.0044$, $\Delta\text{MSE} = -0.00071$.
- **Recommended Placement:** Report Section 4.2 (Multimodal Performance Gains); Presentation Slide 7.

#### 9. Statistical Significance & Bonferroni Threshold
- **File:** `quantitative/statistical_significance.png` (2964 × 1827 px, 300 DPI)
- **Title:** Paired Statistical Hypothesis Testing & Bonferroni Multiple Testing Control (N=15)
- **Type:** Quantitative Hypothesis Testing Plot (Logarithmic p-value Axis)
- **Data Source:** `evaluation_summary.json`, `evaluation_report.md`.
- **What it Communicates:**
  - Displays exact two-tailed paired Student's t-test ($df=14$) and Wilcoxon signed-rank test p-values:
    - Masked SSIM: $p = 0.002101$ (t-test) / $p = 0.001526$ (Wilcoxon).
    - Masked PSNR: $p = 0.103449$ (t-test) / $p = 0.083252$ (Wilcoxon).
    - Masked MSE: $p = 0.183996$ (t-test) / $p = 0.302795$ (Wilcoxon).
    - Masked L1: $p = 0.222937$ (t-test) / $p = 0.302795$ (Wilcoxon).
    - RGB PSNR: $p = 0.3586$ (t-test) / $p = 0.4887$ (Wilcoxon).
    - RGB SSIM: $p = 0.6361$ (t-test) / $p = 0.4887$ (Wilcoxon).
  - Explicit threshold lines for uncorrected $\alpha = 0.05$ and Bonferroni-corrected threshold $\alpha' = 0.0125$ ($0.05 / 4$).
  - **Key Scientific Finding:** Highlights that **Masked SSIM is the ONLY primary metric statistically significant under the corrected threshold**. L1, MSE, and PSNR represent positive directional trends that do not achieve formal significance at $N=15$.
- **Recommended Placement:** Report Section 4.3 (Statistical Significance); Presentation Slide 8.

#### 10. Model Parameter Comparison
- **File:** `quantitative/model_parameter_comparison.png` (3869 × 1621 px, 300 DPI)
- **Title:** Architectural Complexity Audit: E1 Baseline vs E2 Multimodal Fusion
- **Type:** Quantitative Architectural Complexity Plot
- **Data Source:** `ATMOS/phase1_research/models/unet.py` parameter enumeration.
- **What it Communicates:**
  - Left panel: Total parameter counts: E1 = 1,960,845 vs E2 = 1,968,541. Delta = +7,696 parameters (+0.3925%).
  - Right panel: Submodule parameter breakdown on log scale: Shared U-Net Backbone (1,957,037 params / 99.61%), Projections (3,808 in E1 vs 2,224 in E2), Early Fusion (9,280 in E2).
  - Confirms that E2's performance gain is achieved with negligible computational overhead.
- **Recommended Placement:** Report Section 4.4 (Complexity Audit); Presentation Slide 5.

#### 11. Test Cohort Cloud Coverage Distribution
- **File:** `quantitative/test_cloud_coverage_distribution.png` (4168 × 1619 px, 300 DPI)
- **Title:** ATMOS 15-ROI Test Cohort Cloud Coverage Distribution
- **Type:** Quantitative Distribution Plot
- **Data Source:** `ATMOS/artifacts/evaluation_results/per_roi_metrics.csv`.
- **What it Communicates:**
  - Left panel: Test partition by cloud coverage regime: Clear (5 ROIs / 33.3%), Partial Cloud (6 ROIs / 40.0%), Fully Overcast (4 ROIs / 26.7%).
  - Right panel: Per-ROI ranked cloud coverage spectrum with mean line (**44.45%**) and median line (**31.12%**).
  - Shows that the evaluation cohort provides a realistic, uncurated distribution of cloud conditions ranging from 0.0% to 100.0%.
- **Recommended Placement:** Report Section 4.1 (Evaluation Cohort Properties); Presentation Slide 3 or 9.

#### 12. Per-ROI Model Comparison
- **File:** `quantitative/per_roi_model_comparison.png` (4476 × 3155 px, 300 DPI)
- **Title:** Per-ROI Paired Evaluation Across Authoritative Test Cohort (All 15 ROIs Preserved)
- **Type:** Quantitative Paired Scene Comparison (3-Row Shared-X Plot)
- **Data Source:** `ATMOS/artifacts/evaluation_results/per_roi_metrics.csv`.
- **What it Communicates:**
  - Individual paired comparisons for Masked L1, Masked PSNR, and Masked SSIM across all 15 test ROIs labeled with cloud coverage percentages.
  - Transparently displays both favorable ROIs where E2 gains significantly (`roi228824` SSIM +0.1271, `roi808758` PSNR +4.28 dB, `roi597035` PSNR +3.82 dB) and unfavorable ROIs where E1 outperforms E2 (`roi793483` E1 PSNR +3.19 dB, `roi142547` E1 L1 -0.0113, `roi14584` E1 PSNR +2.63 dB).
  - Avoids cherry-picking and documents the real variance of multimodal fusion in satellite remote sensing.
- **Recommended Placement:** Report Section 4.5 (Scene-Level Variance); Presentation Slide 11.

---

### 3.4 Qualitative Reconstruction Visuals (`qualitative/`)

All qualitative figures use a unified, scientifically calibrated 5-column layout:  
`[Cloudy Sentinel-2] | [Sentinel-1 SAR Backscatter] | [E1 Reconstruction] | [E2 Reconstruction] | [Clear Reference Target]`  
- Optical panels (Columns 1, 3, 4, 5) use identical true-color RGB band selection (Red: B04, Green: B03, Blue: B02) and identical Top-of-Atmosphere scaling (`clip(RGB / 0.35, 0, 1)`).
- SAR panels (Column 2) visualize false-color C-band backscatter ($R=\text{VV}, G=\text{VH}, B=\text{Ratio}$), with clear labels indicating microwave surface roughness rather than optical color.

#### 13. Representative Reconstruction Comparison (Master Qualitative Figure)
- **File:** `qualitative/representative_reconstruction_comparison.png` (5239 × 4669 px, 300 DPI)
- **Title:** ATMOS Qualitative Performance Across Cloud Regimes: Cloudy S2 | SAR | E1 Baseline | E2 Fusion | Clear Reference
- **Type:** Multi-Scene Comparative Grid (4 Rows × 5 Columns)
- **Data Source:** Test GeoTIFFs, model checkpoints, `per_roi_metrics.csv`.
- **What it Communicates:**
  - **Row 1 (Low Cloud):** `roi527310` (6.1% cloud cover). Both models retain high structural fidelity; E2 improves PSNR (+2.06 dB) and SSIM (+0.0733) by sharpening agricultural borders.
  - **Row 2 (Moderate Cloud):** `roi382594` (31.1% cloud cover). SAR backscatter guides field boundary synthesis through patchy cumulus clouds; E2 achieves SSIM +0.1000 and PSNR +3.41 dB.
  - **Row 3 (Heavy Overcast):** `roi228824` (100.0% cloud cover). Complete optical occlusion. E1 produces blurry hallucinations, whereas E2 leverages SAR structural contours to recover terrain geometry (SSIM $0.5755 \to 0.7026$, $\Delta = +0.1271$; PSNR +4.14 dB).
  - **Row 4 (Radiometric Challenge):** `roi793483` (90.4% cloud cover). Honest failure/challenge case where E1 achieves higher PSNR (27.72 dB vs 24.52 dB). Illustrates the fundamental physical limitation of C-band SAR: microwaves do not measure optical spectral radiance.
- **Recommended Placement:** Report Section 5.1 (Primary Qualitative Figure); Presentation Slide 9.

#### 14. Low Cloud Coverage Comparison
- **File:** `qualitative/low_cloud_coverage_comparison.png` (5239 × 2459 px, 300 DPI)
- **Title:** ATMOS Qualitative Evaluation: Low Cloud Coverage & Clear Baseline Regimes (0.0% - 6.1% Cloud)
- **Type:** Qualitative Grid (2 Rows × 5 Columns)
- **Data Source:** `roi206315` (0.0% cloud) and `roi527310` (6.1% cloud).
- **What it Communicates:**
  - Evaluates model performance on minimal cloud cover. `roi206315` acts as a crucial sanity check confirming that introducing SAR features does not corrupt or distort naturally cloud-free satellite imagery.
- **Recommended Placement:** Report Section 5.2 (Low Cloud Analysis); Presentation Slide 10 (Supplementary).

#### 15. Moderate Cloud Coverage Comparison
- **File:** `qualitative/moderate_cloud_coverage_comparison.png` (5239 × 2459 px, 300 DPI)
- **Title:** ATMOS Qualitative Evaluation: Moderate Cloud Coverage Regime (31.1% - 36.3% Cloud)
- **Type:** Qualitative Grid (2 Rows × 5 Columns)
- **Data Source:** `roi382594` (31.1% cloud) and `roi597035` (36.3% cloud).
- **What it Communicates:**
  - Evaluates semi-transparent and patchy cumulus clouds. Both scenes demonstrate substantial E2 improvements (`roi382594` PSNR +3.41 dB; `roi597035` PSNR +3.82 dB, SSIM +0.0620), showing effective removal of both cloud tops and ground cloud shadows.
- **Recommended Placement:** Report Section 5.3 (Moderate Cloud Analysis).

#### 16. High Cloud Coverage Comparison
- **File:** `qualitative/high_cloud_coverage_comparison.png` (5239 × 3564 px, 300 DPI)
- **Title:** ATMOS Qualitative Evaluation: High & Full Overcast Cloud Coverage Regimes (100.0% Cloud)
- **Type:** Qualitative Grid (3 Rows × 5 Columns)
- **Data Source:** `roi228824` (100% cloud), `roi808758` (100% cloud), `roi142547` (100% cloud).
- **What it Communicates:**
  - Demonstrates performance under opaque overcast cloud cover where optical sensors receive zero surface reflectance.
  - Shows major structural recovery in `roi228824` (SSIM +0.1271) and `roi808758` (PSNR +4.28 dB, SSIM +0.0796).
  - Also displays `roi142547`, where optical baseline E1 achieves lower L1 error (0.0480 vs 0.0593), demonstrating cross-modal radiometric ambiguity.
- **Recommended Placement:** Report Section 5.4 (Overcast Reconstruction); Presentation Slide 10.

---

## 4. Scientific Audit, Discrepancies & Interpretation Guidelines

### 4.1 Evaluation Cohort Status Audit (15 ROIs)
- **Documented Status:** The manifest designates the 15 scenes as `fresh_test` / `Held-Out Fresh Test`.
- **Experimental Audit:** Inspection of checkpoint training histories (`phase14g_e1_...pt` and `phase14g_e2_...pt`) confirms that early stopping and checkpoint selection strictly monitored `primary_val_loss` (Epoch 52 for E1, Epoch 73 for E2). No test losses were computed during Phase 14G backpropagation.
- **Scientific Caveat:** Because earlier research phases (Phase 13, Phase 14) explored similar AllClear scenes, the 15-ROI test cohort is best characterized as a **development evaluation cohort / frozen evaluation benchmark** rather than an untouched double-blind operational deployment set.

### 4.2 Structural Invariance vs Radiometric Limits
- **The Core Scientific Discovery:** Sentinel-1 C-band SAR backscatter provides physical structural constraints (surface roughness, terrain edges, dielectric contrasts) that significantly improve structural spatial coherence (**Masked SSIM: $+0.0398, p = 0.002101 \ll 0.0125$**).
- **Physical Sensing Limitation:** C-band microwaves cannot measure optical TOA spectral reflectance beneath clouds. Consequently, radiometric metrics (L1, MSE, PSNR) show strong directional improvements (e.g. $-24.6\%$ MSE), but do not meet formal statistical significance after Bonferroni correction at $N=15$.
- **Academic Reporting Requirement:** Claims of statistical superiority must be restricted strictly to **Masked SSIM**. L1, MSE, and PSNR must be reported as non-significant directional trends.

### 4.3 Validation Gap Asymmetry (The 50-Day Phenomenon)
- While the Test cohort exhibits tightly constrained revisit intervals ($4.60 \pm 1.84\text{ days}$), the Primary Validation cohort was deliberately populated with challenging scenes exhibiting large revisit gaps ($20.50 \pm 13.43\text{ days}$).
- 9 of the 10 Primary Validation ROIs exceed 5 days, reaching up to 50 days (`roi177236` in the Western Bahia Cerrado biome).
- **Consequence:** Early stopping stopped models on scenes undergoing natural seasonal phenology, explaining why E1 stopped at epoch 52 and E2 stopped at epoch 73.

---

## 5. Technical Asset Specifications Table

| Category | Filename | Format | Dimensions (px) | DPI | File Size | Primary Purpose |
|:---|:---|:---:|:---:|:---:|:---:|:---|
| **Architecture** | `atmos_complete_research_pipeline.png` | PNG | 5760 × 3210 | 300 | 2.11 MB | Master end-to-end research workflow |
| **Architecture** | `atmos_complete_research_pipeline.svg` | SVG | Vector | — | 620 KB | Scalable vector graphic for publication |
| **Architecture** | `model_architecture_e1_e2.png` | PNG | 5460 × 3360 | 300 | 1.25 MB | Exact layer & parameter parity diagram |
| **Architecture** | `model_architecture_e1_e2.svg` | SVG | Vector | — | 348 KB | Scalable vector graphic for publication |
| **Architecture** | `phase2_inference_pipeline.png` | PNG | 5460 × 2910 | 300 | 1.32 MB | Sliding-window tiling & blending workflow |
| **Architecture** | `phase2_inference_pipeline.svg` | SVG | Vector | — | 426 KB | Scalable vector graphic for publication |
| **Methodology** | `dataset_and_roi_split.png` | PNG | 4860 × 2910 | 300 | 697 KB | 82 ROI 4-way split & storage layout |
| **Methodology** | `preprocessing_pipeline.png` | PNG | 4860 × 3060 | 300 | 1.00 MB | Dual sensor normalization & tensor shapes |
| **Methodology** | `evaluation_methodology.png` | PNG | 4860 × 2910 | 300 | 1.13 MB | 5-step evaluation & Bonferroni flowchart |
| **Quantitative** | `metric_comparison.png` | PNG | 4763 × 1376 | 300 | 582 KB | 4-panel primary metric comparison |
| **Quantitative** | `metric_improvement_percentage.png` | PNG | 4166 × 1697 | 300 | 416 KB | % reductions vs absolute physical deltas |
| **Quantitative** | `statistical_significance.png` | PNG | 2964 × 1827 | 300 | 224 KB | Log-scale p-values & Bonferroni line |
| **Quantitative** | `model_parameter_comparison.png` | PNG | 3869 × 1621 | 300 | 268 KB | 1.96M vs 1.97M parameter complexity |
| **Quantitative** | `test_cloud_coverage_distribution.png` | PNG | 4168 × 1619 | 300 | 336 KB | 15-ROI cloud spectrum & mean/median |
| **Quantitative** | `per_roi_model_comparison.png` | PNG | 4476 × 3155 | 300 | 405 KB | Per-ROI paired metrics across all 15 ROIs |
| **Qualitative** | `representative_reconstruction_comparison.png` | PNG | 5239 × 4669 | 300 | 4.14 MB | 4-row 5-column master qualitative figure |
| **Qualitative** | `low_cloud_coverage_comparison.png` | PNG | 5239 × 2459 | 300 | 2.21 MB | 2-row low cloud & clear baseline |
| **Qualitative** | `moderate_cloud_coverage_comparison.png` | PNG | 5239 × 2459 | 300 | 2.27 MB | 2-row moderate patchy cloud removal |
| **Qualitative** | `high_cloud_coverage_comparison.png` | PNG | 5239 × 3564 | 300 | 2.71 MB | 3-row overcast & challenge scenes |

*All files verified and accessible in `artifacts/visualizations/` and `ATMOS/artifacts/visualizations/`.*

