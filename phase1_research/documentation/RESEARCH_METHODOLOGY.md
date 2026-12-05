# ATMOS: Research Methodology & Dataset Specification
**Authoritative Experimental Benchmark:** Phase 14G  
**Project:** Multimodal SAR-Optical Cloud Removal in Sentinel-2 Satellite Imagery  
**Date of Audit & Specification:** November 20, 2026  
**Status:** Authoritative Research Record  

---

## 1. Dataset Composition and Cohort Splits

The ATMOS platform is benchmarked on the **AllClear dataset** (Zhou et al., NeurIPS 2024, Cornell University), utilizing co-registered Sentinel-2 Level-1C multispectral optical imagery and Sentinel-1 Ground Range Detected (GRD) Synthetic Aperture Radar (SAR) backscatter.

The authoritative benchmark consists of exactly **82 Regions of Interest (ROIs)** partitioned across four disjoint cohorts to ensure strict isolation:

| Cohort Split | ROI Count ($N$) | Raster Count (5 per ROI) | Manifest File | Manifest SHA-256 | Experimental Role |
|---|---|---|---|---|---|
| **Training** | 50 | 250 GeoTIFFs | `reports/phase14/phase14g_train_manifest.json` | `97a61dd0...` | Model optimization via backpropagation (AdamW, 100 max epochs) |
| **Primary Validation** | 10 | 50 GeoTIFFs | `reports/phase14/phase14g_primary_val_manifest.json` | `282c503c...` | Checkpoint selection & early stopping criterion (patience = 25 epochs) |
| **Secondary Validation** | 7 | 35 GeoTIFFs | `reports/phase14/phase14g_secondary_val_manifest.json` | `22dfc616...` | Generalization monitoring across distinct biogeographic zones |
| **Held-Out Fresh Test** | 15 | 75 GeoTIFFs | `reports/phase14/phase14g_fresh_test_manifest.json` | `716f288c...` | Final scientific evaluation (completely unaccessed during training) |
| **Total Cohort** | **82** | **410 GeoTIFFs** | — | — | **Zero spatial overlap between splits** |

---

## 2. Physical Storage Architecture: Two Active Directories

A critical forensic finding is that active Phase 14G benchmark imagery is physically hosted across **two active repository directories**:

1. **`data/phase13/`:** Hosts **50 active ROIs** (250 GeoTIFFs)
   - 40 Training ROIs
   - 10 Primary Validation ROIs (all 10 primary validation scenes reside here)
2. **`data/phase14/expanded/`:** Hosts **32 active ROIs** (160 GeoTIFFs)
   - 10 Training ROIs
   - 7 Secondary Validation ROIs
   - 15 Fresh Held-Out Test ROIs (all 15 fresh test scenes reside here)

> [!CAUTION]
> Neither `data/phase13/` nor `data/phase14/expanded/` can be archived, moved, or deleted in isolation. Both contain active runtime benchmark data referenced directly by the Phase 14G manifests.

Each ROI contains five Cloud-Optimized GeoTIFFs (COGs) of dimension $256 \times 256$ pixels at 10m/pixel ground sampling distance ($2.56 \times 2.56\text{ km}$ footprint):
- `input_s2.tif`: 13-band cloudy Sentinel-2 Level-1C Top-of-Atmosphere (TOA) reflectance.
- `input_s1.tif`: 2-band Sentinel-1 C-band SAR backscatter (Band 1 = VV, Band 2 = VH).
- `input_mask.tif`: 5-band cloud/shadow mask (`cloud_prob`, `clouds_30`, `clouds_100`, `shadows_basic_30`, `shadows_thres_30`).
- `target_s2.tif`: 13-band clear temporal reference Sentinel-2 TOA reflectance.
- `target_mask.tif`: 5-band clear reference quality mask.

---

## 3. Sensor Preprocessing and Normalization

Implemented in [`src/data/phase14/dataset.py:100-155`](file:///home/mml_project/Desktop/MML_Project/MML_SAR_Optical_Cloud_Removal/src/data/phase14/dataset.py#L100-L155):

### 3.1 Optical Preprocessing (Sentinel-2)
- Input: 13 multispectral channels ordered as follows:
  `[B01, B02, B03, B04, B05, B06, B07, B08, B8A, B09, B10, B11, B12]`.
- Raw Units: Digital numbers ($DN \in [0, 10000]$).
- Normalization Formula:
  $$\text{norm\_opt} = \frac{\text{clip}(DN_{\text{raw}}, 0, 10000)}{10000.0} \in [0.0, 1.0]$$
- Deprocessing (Physical Inversion): $DN = \text{tensor} \times 10000.0$.

### 3.2 SAR Preprocessing (Sentinel-1)
- Input: 2 polarizations (Channel 0 = VV, Channel 1 = VH).
- Storage State in AllClear GeoTIFFs: **Already calibrated in Decibels (dB)**.
- No logarithmic conversion is performed during Phase 14G ingestion because values are already in dB.
- Independent Channel Clipping and Scaling:
  - **VV Channel:** Clipped to $[-25.0\text{ dB}, 0.0\text{ dB}]$:
    $$\text{norm\_vv} = \frac{\text{clip}(\sigma^0_{\text{dB, VV}}, -25.0, 0.0) - (-25.0)}{25.0} \in [0.0, 1.0]$$
  - **VH Channel:** Clipped to $[-32.5\text{ dB}, 0.0\text{ dB}]$:
    $$\text{norm\_vh} = \frac{\text{clip}(\sigma^0_{\text{dB, VH}}, -32.5, 0.0) - (-32.5)}{32.5} \in [0.0, 1.0]$$

---

## 4. Evaluation Mask Definitions and Scientific Scope

Implemented in [`src/data/phase14/dataset.py:270-285`](file:///home/mml_project/Desktop/MML_Project/MML_SAR_Optical_Cloud_Removal/src/data/phase14/dataset.py#L270-L285) and [`src/data/phase14/engine.py:36`](file:///home/mml_project/Desktop/MML_Project/MML_SAR_Optical_Cloud_Removal/src/data/phase14/engine.py#L36):

### 4.1 Mask Definitions
1. **Input Cloud Mask ($M_{\text{cloud}}$):**
   $$M_{\text{cloud}}(x, y) = (\text{input\_clouds\_30}(x, y) > 0)$$
2. **Target Valid Mask ($M_{\text{target\_valid}}$):**
   $$M_{\text{target\_valid}}(x, y) = (\text{target\_clouds\_30} = 0) \land (\text{target\_shadows\_thres\_30} = 0) \land \text{isfinite}(Y_{\text{target}})$$

### 4.2 Distinction Between Whole-Scene Evaluation and Cloud-Region Evaluation
In the authoritative Phase 14G evaluation pipeline ([`src/data/phase14/evaluate.py:546-555`](file:///home/mml_project/Desktop/MML_Project/MML_SAR_Optical_Cloud_Removal/src/data/phase14/evaluate.py#L546-L555)):
- **Actual Evaluation Mask Used:** `mask = batch["target_valid_mask"]`.
- The reported metrics (`masked_l1`, `masked_mse`, `masked_psnr`, `masked_ssim`) are evaluated over **all target-valid clear pixels** across the entire $256 \times 256$ raster, rather than strictly over cloud-occluded pixels ($M_{\text{cloud}} \land M_{\text{target\_valid}}$).
- **Scientific Justification:** Evaluating across all target-valid pixels ensures that:
  1. The model is penalized for hallucinations or radiometric distortions introduced into cloud-free ground regions.
  2. Clear background structural context is preserved.
  3. Every test scene contributes stably to metric calculations without division-by-zero on lightly clouded scenes.
- Total evaluated valid pixels across the 15 fresh test ROIs: **981,804 spatial pixels** (12,763,452 spectral elements across 13 bands).

---

## 5. Temporal Acquisition Gap Characteristics

### 5.1 SAR-Optical Temporal Concurrence
- Minimum SAR-Optical Gap: $-40.54\text{ hours}$ (SAR acquired 40.5h prior to optical).
- Maximum SAR-Optical Gap: $+43.28\text{ hours}$ (SAR acquired 43.3h following optical).
- Mean Gap: $+2.79\text{ hours}$, Median Gap: $+0.73\text{ hours}$.
- **Concurrence Status:** Over $95\%$ of acquisitions occur within $\pm 36\text{ hours}$, ensuring structural and surface roughness conditions remain physically coupled.

### 5.2 Target-Input Gap Distributions by Split
Sentinel-2 revisits occur every 5 days (combining S2A and S2B orbits):

| Cohort | Minimum Gap | Maximum Gap | Mean Gap | Median Gap | Gaps $> 5.0\text{ d}$ |
|---|---|---|---|---|---|
| **Train** ($N=50$) | 1.99 days | 15.00 days | 5.84 days | 5.00 days | 13 / 50 ($26.0\%$) |
| **Primary Val** ($N=10$) | 5.00 days | 50.00 days | 20.50 days | 20.00 days | 9 / 10 ($90.0\%$) |
| **Secondary Val** ($N=7$) | 1.99 days | 5.00 days | 4.14 days | 5.00 days | 0 / 7 ($0.0\%$) |
| **Fresh Test** ($N=15$) | 1.99 days | 10.00 days | 4.60 days | 5.00 days | 1 / 15 ($6.7\%$) |
| **Overall** ($N=82$) | **1.99 days** | **50.00 days** | **7.26 days** | **5.00 days** | **23 / 82 ($28.0\%$)** |

### 5.3 Target Acquisition Directionality: Antecedent vs Subsequent
- **35 ROIs ($42.7\%$)** utilize a clear target acquisition dated **BEFORE** the cloudy observation.
- **47 ROIs ($57.3\%$)** utilize a clear target acquisition dated **AFTER** the cloudy observation.
- **Scientific Terminology:** Reference imagery must be designated as **"temporally distinct reference acquisitions"**, not "subsequent revisits".

### 5.4 Primary Validation Gap Mismatch
- While the Fresh Test cohort exhibits tightly constrained revisit intervals ($4.60 \pm 1.84\text{ days}$), the Primary Validation cohort was deliberately populated with challenging scenes exhibiting large revisit gaps ($20.50 \pm 13.43\text{ days}$).
- 9 of the 10 Primary Validation ROIs exceed 5 days, reaching up to 25 days (`roi446995`, `roi122219`, `roi562283`), 30 days (`roi27318`), and 50 days (`roi177236`).
- **Impact on Early Stopping:** Early stopping monitored validation loss on scenes undergoing natural seasonal phenology (vegetation green-up, crop harvest, soil moisture shifts). Consequently, E1 stopped at epoch 52 (val loss = 0.029899) and E2 stopped at epoch 73 (val loss = 0.031076).

### 5.5 Case Study: The 50-Day `roi177236` Exception
- **Coordinates:** Lat = $-12.70^{\circ}$, Lon = $-45.95^{\circ}$ (Western Bahia, Brazil; Cerrado biome).
- **Cloudy Input:** November 25, 2022 at 13:25:56 UTC.
- **Clear Target Reference:** October 6, 2022 at 13:26:04 UTC (Signed gap: $-49.9999\text{ days}$).
- **Climatological Reason:** October/November marks the onset of the tropical convective wet season. Across 10 consecutive satellite revisits, persistent overcast cloud cover obscured the region. October 6 was the nearest cloud-free scene meeting full quality validation (`target_valid_fraction = 1.0`).

---

## 6. Corrected Statistical Findings and Multiple Testing Audit

Evaluated on the 15 Fresh Held-Out Test ROIs ($df = 14$):

| Metric | E1 (Optical Baseline) | E2 (Multimodal Fusion) | Absolute Delta | Relative Change | Student's $t$ ($df=14$) | Wilcoxon Signed-Rank | Bonferroni Significant? ($\alpha'=0.0125$) |
|---|---|---|---|---|---|---|:---:|
| **Masked L1** | $0.0369 \pm 0.0144$ | $0.0325 \pm 0.0123$ | $-0.0044$ | $-11.90\%$ | $p = 0.2229$ | $p = 0.3028$ | No |
| **Masked MSE** | $0.002883 \pm 0.0022$ | $0.002174 \pm 0.0015$ | $-0.000709$ | $-24.59\%$ | $p = 0.1840$ | $p = 0.3028$ | No |
| **Masked PSNR** | $26.56 \pm 3.30\text{ dB}$ | $27.73 \pm 3.46\text{ dB}$ | $+1.168\text{ dB}$ | $+4.40\%$ | $p = 0.1034$ | $p = 0.0833$ | No |
| **Masked SSIM** | $0.7842 \pm 0.0911$ | $0.8240 \pm 0.0730$ | $+0.0398$ | $+5.07\%$ | $\mathbf{p = 0.002101}$ | $\mathbf{p = 0.001526}$ | **YES ($\mathbf{p < 0.0125}$)** |
| **RGB PSNR** | $30.75\text{ dB}$ | $31.47\text{ dB}$ | $+0.727\text{ dB}$ | $+2.36\%$ | $p = 0.3586$ | $p = 0.4887$ | Diagnostic |
| **RGB SSIM** | $0.8734$ | $0.8779$ | $+0.0045$ | $+0.51\%$ | $p = 0.6361$ | $p = 0.4887$ | Diagnostic |

### 6.1 Scientific Interpretation
1. **Structural Invariance:** Sentinel-1 C-band SAR backscatter provides physical structural constraints (surface roughness, terrain edges, dielectric contrasts) that significantly improve structural spatial coherence (**Masked SSIM: $+0.0398, p = 0.002101$**).
2. **Radiometric Limits:** C-band microwaves cannot directly sense optical spectral radiance beneath clouds. Consequently, radiometric metrics (L1, MSE, PSNR) show strong directional improvements (e.g. $-24.6\%$ MSE), but do not meet formal statistical significance after Bonferroni correction at $N=15$.
3. **Academic Reporting Requirement:** Claims of statistical superiority must be restricted strictly to **Masked SSIM**. L1, MSE, and PSNR must be reported as non-significant directional trends.

