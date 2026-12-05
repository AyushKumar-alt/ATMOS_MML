# Phase 14G Paired Evaluation Report: TEST Cohort

- **Evaluation Timestamp**: `2026-11-16T10:29:56.377893+00:00`
- **Split**: `test` (15 ROIs)
- **Manifest**: `/home/mml_project/Desktop/MML_Project/MML_SAR_Optical_Cloud_Removal/reports/phase14/phase14g_fresh_test_manifest.json`
- **E1 Checkpoint**: `/home/mml_project/Desktop/MML_Project/MML_SAR_Optical_Cloud_Removal/checkpoints/phase14/e1_optical_only/phase14g_e1_optical_only_e1_best.pt` (Epoch 52)
- **E2 Checkpoint**: `/home/mml_project/Desktop/MML_Project/MML_SAR_Optical_Cloud_Removal/checkpoints/phase14/e2_multimodal_fusion/phase14g_e2_multimodal_fusion_e2_best.pt` (Epoch 73)

---

## 1. Macro-Average Results (Per-ROI Mean ± Std)

| Metric | E1 (Optical-Only) | E2 (Multimodal Fusion) | Delta (E2 - E1) | Favoring Modality |
|---|---:|---:|---:|:---:|
| **Masked L1 Loss** | 0.0369 ± 0.0144 | 0.0325 ± 0.0123 | -0.0044 | E2 (SAR+Opt) |
| **Masked MSE** | 0.002883 ± 0.002216 | 0.002174 ± 0.001471 | -0.000709 | E2 (SAR+Opt) |
| **Masked PSNR (dB)** | 26.56 ± 3.30 | 27.73 ± 3.46 | +1.17 dB | E2 (SAR+Opt) |
| **Masked SSIM** | 0.7842 ± 0.0911 | 0.8240 ± 0.0730 | +0.0398 | E2 (SAR+Opt) |
| **RGB PSNR (dB)** | 30.75 ± 2.58 | 31.47 ± 4.21 | +0.73 dB | E2 (SAR+Opt) |
| **RGB SSIM** | 0.8734 ± 0.0933 | 0.8779 ± 0.1081 | +0.0045 | E2 (SAR+Opt) |

---

## 2. Pooled Error Metrics (Across All Valid Elements)

| Metric | E1 (Optical-Only) | E2 (Multimodal Fusion) | Delta (E2 - E1) |
|---|---:|---:|---:|
| **Pooled L1** | 0.0369 | 0.0325 | -0.0044 |
| **Pooled MSE** | 0.002884 | 0.002173 | -0.000711 |
| **Pooled PSNR (dB)** | 25.40 | 26.63 | +1.23 dB |

---

## 3. Paired Statistical Hypothesis Tests

*Note: Paired t-test p-values report exact two-tailed Student's t-distribution with $df=14$ ($N=15$ paired observations). Historical normal-approximation ($z$-score) values are retained in parentheses for provenance.*

| Metric | Mean Paired Diff | 95% CI | Wilcoxon p-value | Exact Paired t-test p-value ($df=14$) | Bonferroni Significant? ($\alpha'=0.0125$) |
|---|---:|---:|---:|---:|:---:|
| **Masked L1** | -0.0044 | [-0.0118, +0.0030] | 0.3028 | **0.2229** (hist z: 0.2022) | No |
| **Masked MSE** | -0.0007 | [-0.0018, +0.0004] | 0.3028 | **0.1840** (hist z: 0.1622) | No |
| **Masked PSNR** | +1.17 dB | [-0.27, +2.61] | 0.0833 | **0.1034** (hist z: 0.0815) | No |
| **Masked SSIM** | +0.0398 | [+0.0171, +0.0625] | 0.0015 | **0.0021** (hist z: 0.0002) | **YES ($p < 0.0125$)** |
| **RGB PSNR** | +0.73 dB | [-0.92, +2.37] | 0.4887 | **0.3586** (hist z: 0.3425) | Diagnostic |
| **RGB SSIM** | +0.0045 | [-0.0154, +0.0243] | 0.4887 | **0.6361** (hist z: 0.6287) | Diagnostic |

---

## 4. Per-ROI Results Summary

| ROI ID | Cloud Cov | Valid % | E1 L1 | E2 L1 | Δ L1 | E1 PSNR | E2 PSNR | Δ PSNR | E1 SSIM | E2 SSIM | Δ SSIM |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `roi206315` | 0.0% | 100.0% | 0.0233 | 0.0206 | -0.0027 | 29.87 | 30.91 | +1.04 | 0.7985 | 0.8329 | +0.0344 |
| `roi527310` | 6.1% | 100.0% | 0.0553 | 0.0449 | -0.0103 | 22.60 | 24.66 | +2.06 | 0.7239 | 0.7972 | +0.0733 |
| `roi620183` | 100.0% | 100.0% | 0.0305 | 0.0282 | -0.0023 | 27.75 | 28.98 | +1.23 | 0.9126 | 0.8992 | -0.0133 |
| `roi14584` | 0.0% | 100.0% | 0.0212 | 0.0296 | +0.0085 | 31.08 | 28.45 | -2.63 | 0.8931 | 0.9295 | +0.0364 |
| `roi808758` | 100.0% | 100.0% | 0.0565 | 0.0332 | -0.0233 | 21.62 | 25.90 | +4.28 | 0.8163 | 0.8959 | +0.0796 |
| `roi382594` | 31.1% | 100.0% | 0.0430 | 0.0290 | -0.0140 | 23.70 | 27.11 | +3.41 | 0.7011 | 0.8012 | +0.1000 |
| `roi778680` | 0.0% | 100.0% | 0.0218 | 0.0154 | -0.0064 | 30.63 | 33.50 | +2.87 | 0.7798 | 0.8077 | +0.0279 |
| `roi816908` | 3.3% | 98.3% | 0.0326 | 0.0422 | +0.0096 | 27.00 | 25.41 | -1.60 | 0.7691 | 0.7862 | +0.0172 |
| `roi597035` | 36.3% | 100.0% | 0.0353 | 0.0218 | -0.0135 | 27.08 | 30.90 | +3.82 | 0.8282 | 0.8902 | +0.0620 |
| `roi142547` | 100.0% | 100.0% | 0.0480 | 0.0593 | +0.0113 | 24.29 | 22.36 | -1.94 | 0.8087 | 0.8183 | +0.0095 |
| `roi228824` | 100.0% | 100.0% | 0.0680 | 0.0351 | -0.0330 | 21.22 | 25.36 | +4.14 | 0.5755 | 0.7026 | +0.1271 |
| `roi442376` | 99.5% | 99.8% | 0.0339 | 0.0387 | +0.0048 | 26.30 | 25.30 | -0.99 | 0.6446 | 0.6547 | +0.0101 |
| `roi793483` | 90.4% | 100.0% | 0.0311 | 0.0469 | +0.0158 | 27.72 | 24.52 | -3.19 | 0.8721 | 0.8566 | -0.0155 |
| `roi355334` | 0.0% | 100.0% | 0.0326 | 0.0269 | -0.0057 | 26.59 | 28.36 | +1.78 | 0.8114 | 0.8445 | +0.0330 |
| `roi732083` | 0.0% | 100.0% | 0.0210 | 0.0162 | -0.0048 | 31.01 | 34.25 | +3.24 | 0.8275 | 0.8426 | +0.0151 |
