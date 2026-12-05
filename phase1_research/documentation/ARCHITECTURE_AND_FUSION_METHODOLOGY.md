# ATMOS: Architectural Design, Multimodal Fusion Strategy, and Methodological Specification

**Authoritative Technical Reference Document**  
**Project:** ATMOS (Atmospheric Turbidity Mitigation & Optical Synthesis): Multimodal SAR-Optical Fusion for Cloud Removal in Sentinel-2 Satellite Imagery  
**Experimental Cohort:** Phase 14G Held-Out Scientific Benchmark  
**Date:** November 2026  

---

## Executive Summary

ATMOS investigates whether incorporating **active microwave Synthetic Aperture Radar (SAR) observations from Sentinel-1** can systematically improve the reconstruction of **cloud-obscured passive optical imagery from Sentinel-2**. Optical satellite sensors (visible, near-infrared, and shortwave infrared) operate within spectral windows that are readily scattered and absorbed by clouds and atmospheric aerosols. Conversely, C-band SAR radiates microwave pulses that penetrate clouds, haze, and rain unaffected by solar illumination.

This document provides a comprehensive, rigorous technical breakdown of:
1. The **architectural design decisions** governing the ATMOS neural network models.
2. The **multimodal fusion strategy** (Early Feature-Level Hybrid Fusion) and its physical and mathematical justification.
3. The **hierarchical feature extraction pipeline** based on a custom GroupNorm U-Net backbone.
4. The **sensor normalization and preprocessing methodologies** for asymmetric physical domains.
5. The **objective loss formulation** (Target-Clear L1 loss masked by cloud-free ground truth).
6. The **paired statistical evaluation methodology** (Student's $t$-test and Wilcoxon signed-rank test).
7. The **complete end-to-end one-to-one pipeline**, connecting data ingestion, preprocessing, dual-stream feature extraction, early fusion, encoder-decoder synthesis, standalone CLI inference, and interactive web visualization.

---

## 1. High-Level System Architecture & End-to-End Pipeline

The complete ATMOS research platform is structured as an end-to-end multi-phase pipeline that enforces strict data isolation, reproducible training, frozen model evaluation, standalone CLI inference, and interactive full-stack visualization:

```mermaid
flowchart TD
    subgraph Data["1. Sensor Data Acquisition & Preprocessing"]
        S2_Raw["Sentinel-2 L1C (13 Bands)<br/>Top-of-Atmosphere Reflectance<br/>[DN: 0 to 10000]"]
        S1_Raw["Sentinel-1 GRD (2 Bands)<br/>C-Band SAR Backscatter: VV, VH<br/>[dB Scale: -35dB to +5dB]"]
        Mask_Raw["Quality & Cloud Masks<br/>cloud_prob, clouds_30, shadows"]

        S2_Norm["Optical Normalization<br/>clip(DN, 0, 10000) / 10000.0<br/>Range: [0.0, 1.0]"]
        S1_Norm["SAR Channel-Wise Scaling<br/>VV: clip(dB, -25, 0) -> [0, 1]<br/>VH: clip(dB, -32.5, 0) -> [0, 1]"]
        Mask_Calc["Clear-Sky Target Mask<br/>M_valid = (target_cloud == 0) & finite"]

        S2_Raw --> S2_Norm
        S1_Raw --> S1_Norm
        Mask_Raw --> Mask_Calc
    end

    subgraph Models["2. Deep Learning Models (Phase 1 Research)"]
        subgraph E1["E1: Optical-Only Baseline (1.96M params)"]
            E1_Proj["Optical Projection<br/>Conv2d(13 -> 32) + GN(4) + ReLU"]
            E1_UNet["Shared U-Net Backbone<br/>Encoder (32->64->128)<br/>Bottleneck (256)<br/>Decoder (128->64->32)<br/>Final Conv(32 -> 13)"]
            E1_Proj --> E1_UNet
        end

        subgraph E2["E2: Multimodal Fusion Model (1.97M params)"]
            E2_OptProj["Optical Projection Stream<br/>Conv2d(13 -> 16) + GN(4) + ReLU"]
            E2_SarProj["SAR Projection Stream<br/>Conv2d(2 -> 16) + GN(4) + ReLU"]
            E2_Cat["Cross-Modal Concatenation<br/>torch.cat([SAR, Opt], dim=1)<br/>Shape: [B, 32, H, W]"]
            E2_FuseConv["Dedicated Fusion Layer<br/>Conv2d(32 -> 32) + GN(4) + ReLU"]
            E2_UNet["Shared U-Net Backbone<br/>(Identical topology to E1)"]

            E2_OptProj --> E2_Cat
            E2_SarProj --> E2_Cat
            E2_Cat --> E2_FuseConv
            E2_FuseConv --> E2_UNet
        end
    end

    subgraph Optimization["3. Training & Objective Loss"]
        Loss["Target-Clear Masked L1 Loss<br/>L = sum(M_valid * |Y_pred - Y_target|) / sum(M_valid)<br/>AdamW Optimizer, Cosine Annealing LR"]
    end

    subgraph Evaluation["4. Frozen Evaluation & Statistical Validation"]
        TestSet["Held-Out Test Set (N = 15 Scenes)<br/>981,804 Valid Spatial Pixels<br/>12,763,452 Multi-Band Elements"]
        Metrics["Primary: Masked L1, MSE, PSNR, SSIM<br/>Secondary: RGB PSNR, RGB SSIM"]
        Stats["Paired Student's t-test (df = 14)<br/>Wilcoxon Signed-Rank Test<br/>Bonferroni alpha = 0.0125"]
    end

    subgraph Inference["5. Phase 2 Standalone Inference"]
        CLI["phase2_inference/run_inference.py<br/>Loads Frozen PyTorch Checkpoints<br/>Outputs Multi-Band GeoTIFFs"]
    end

    subgraph WebApp["6. Phase 3 Interactive Research Platform"]
        Backend["FastAPI Backend (Port 8008)<br/>ROI Endpoints, 11-Channel Streaming"]
        Frontend["Vite + React + Tailwind (Port 5173)<br/>5-Panel Sync Viewer, Swipe Slider, Error Maps"]
    end

    S2_Norm --> E1_Proj
    S2_Norm --> E2_OptProj
    S1_Norm --> E2_SarProj

    E1_UNet --> Loss
    E2_UNet --> Loss

    Loss --> TestSet
    TestSet --> Metrics --> Stats
    E2_UNet -.-> CLI
    CLI -.-> Backend
    Stats -.-> Backend
    Backend <-->|REST API Proxy| Frontend
```

---

## 2. Multimodal Fusion Strategy: Taxonomy, Architecture, and Justification

### 2.1 The Core Scientific Question
In Earth observation and remote sensing, cloud removal is an ill-posed inverse problem. When dense clouds obscure an area, the optical signal $Y_{\text{optical}}$ is completely attenuated:

$$Y_{\text{cloudy}} = \tau \cdot Y_{\text{surface}} + L_{\text{path}}$$

where $\tau \approx 0$ under thick cumulus clouds and $L_{\text{path}}$ is dominant atmospheric path radiance. Optical-only models must infer the occluded surface purely from surrounding spatial context or learned prior landscape statistics.

SAR provides an auxiliary, non-attenuated signal $Y_{\text{SAR}}$ acquired at microwave frequencies ($\lambda \approx 5.55\text{ cm}$ for Sentinel-1 C-band). SAR backscatter $\sigma^0$ is sensitive to:
1. **Surface roughness** (diffuse scattering vs. specular reflection).
2. **Dielectric permittivity** (soil moisture and vegetation water content).
3. **Geometric structure** (urban corner reflectors, double-bounce scattering, vegetation canopy volume scattering).

The architectural question is: **At what stage and through which mechanism should SAR and optical data be fused inside the deep neural network?**

---

### 2.2 Taxonomy of Multimodal Fusion Approaches

Multimodal deep learning architectures fall into three broad categories:

```
                      Multimodal Fusion Paradigms
                                   │
         ┌─────────────────────────┼─────────────────────────┐
         ▼                         ▼                         ▼
   Early Fusion               Mid-Level /               Late Fusion /
  (Input-Level)           Intermediate Fusion         (Decision-Level)
         │                         │                         │
 ┌───────┴───────┐                 │                 ┌───────┴───────┐
 ▼               ▼                 ▼                 ▼               ▼
Naive Raw     Hybrid Early     Dual Encoders     Independent      Ensemble /
Stacking     Feature-Level   Cross-Attention      Predictions    Residual Add
(15 channels) (Modality Proj) (Multi-Scale)      (E1 + SAR-Net)   (Post-hoc)
```

| Fusion Paradigm | Description | Parameter Overhead | Advantages | Disadvantages | Selected in ATMOS? |
|---|---|---|---|---|:---:|
| **Naive Raw Early Fusion** | Direct channel stacking of 13 S2 + 2 SAR bands into a single 15-channel convolution. | Zero | Minimal compute; straightforward implementation. | Forces single filter to combine fundamentally incompatible units ($DN$ vs $\text{dB}$) in the very first layer. | ❌ Rejected |
| **Hybrid Early Feature Fusion** | Modality-specific projections ($13 \to 16$ and $2 \to 16$), channel concatenation ($32$), and a dedicated cross-modal convolution ($32 \to 32$) before the shared encoder. | Minimal (+7,696 params / +0.39%) | Allows modality-specific calibration; enables early cross-modal spatial interaction; preserves strict parameter parity. | Requires tuning initial channel split. | **✅ SELECTED (E2)** |
| **Mid-Level (Intermediate) Fusion** | Parallel encoders for SAR and optical with cross-attention or feature fusion at each scale ($H/2, H/4, H/8$). | High (+80% to +150% params) | Rich multi-scale modality interaction at latent resolutions. | Breaks strict parameter parity with E1; significantly slower inference; prone to overfitting on small cohorts. | ❌ Rejected |
| **Late (Decision) Fusion** | Separate optical and SAR networks; outputs are blended via weighted average or learned residual map. | Extreme (+100% params) | Modular training of each stream independently. | SAR cannot guide the structural spatial encoding of optical features in early layers. | ❌ Rejected |

---

### 2.3 Detailed Architectural Design of E2 Fusion

In ATMOS, Model E2 implements **Early Feature-Level Hybrid Fusion**:

```mermaid
graph TD
    subgraph Inputs["Multi-Sensor Inputs (256 x 256)"]
        S2["Cloudy Sentinel-2 Optical<br/>Shape: [B, 13, 256, 256]<br/>Channels: B01..B12 (10-60m resample)"]
        S1["Sentinel-1 SAR Backscatter<br/>Shape: [B, 2, 256, 256]<br/>Channels: VV, VH (10m resample)"]
    end

    subgraph Projections["Domain-Specific Input Projections"]
        OptProj["Optical Projection Block (opt_proj)<br/>- Conv2d(13 -> 16, kernel=3, pad=1, bias=False)<br/>- GroupNorm(num_groups=4, num_channels=16)<br/>- ReLU(inplace=True)<br/>Output: [B, 16, 256, 256]"]

        SarProj["SAR Projection Block (sar_proj)<br/>- Conv2d(2 -> 16, kernel=3, pad=1, bias=False)<br/>- GroupNorm(num_groups=4, num_channels=16)<br/>- ReLU(inplace=True)<br/>Output: [B, 16, 256, 256]"]
    end

    subgraph FusionLayer["Cross-Modal Interaction Layer"]
        Concat["Channel Concatenation (torch.cat)<br/>16 Optical Channels + 16 SAR Channels<br/>Output: [B, 32, 256, 256]"]

        FuseConv["Dedicated Fusion Block (fusion)<br/>- Conv2d(32 -> 32, kernel=3, pad=1, bias=False)<br/>- GroupNorm(num_groups=4, num_channels=32)<br/>- ReLU(inplace=True)<br/>Output: [B, 32, 256, 256]"]
    end

    subgraph Backbone["Shared U-Net Encoder-Decoder Backbone"]
        Encoder["Hierarchical Encoder (enc1 -> pool1 -> enc2 -> pool2 -> enc3 -> pool3)<br/>Channels: 32 -> 64 -> 128<br/>Resolution: 256 -> 128 -> 64 -> 32"]
        Bottleneck["Bottleneck (bottleneck)<br/>Channels: 256<br/>Resolution: [B, 256, 32, 32]"]
        Decoder["Decoder with Skip Connections (up3+dec3 -> up2+dec2 -> up1+dec1)<br/>Channels: 128 -> 64 -> 32<br/>Resolution: 32 -> 64 -> 128 -> 256"]
        Final["Final Projection (final_conv)<br/>Conv2d(32 -> 13, kernel=1)<br/>Output: [B, 13, 256, 256]"]
    end

    S2 --> OptProj
    S1 --> SarProj
    OptProj --> Concat
    SarProj --> Concat
    Concat --> FuseConv
    FuseConv --> Encoder --> Bottleneck --> Decoder --> Final
```

#### Step-by-Step Mathematical Flow of the Fusion Mechanism:

1. **Optical Stream Transformation:**
   The 13-band Sentinel-2 input $X_{\text{opt}} \in \mathbb{R}^{B \times 13 \times H \times W}$ is projected into a 16-channel intermediate feature space:
   $$F_{\text{opt}} = \text{ReLU}\left(\text{GN}_4\left(W_{\text{opt}} * X_{\text{opt}}\right)\right) \in \mathbb{R}^{B \times 16 \times H \times W}$$
   where $W_{\text{opt}} \in \mathbb{R}^{16 \times 13 \times 3 \times 3}$ and $*$ denotes 2D spatial convolution with stride 1 and padding 1.

2. **SAR Stream Transformation:**
   The 2-band Sentinel-1 input $X_{\text{sar}} \in \mathbb{R}^{B \times 2 \times H \times W}$ (VV and VH polarizations) is projected into a separate 16-channel intermediate feature space:
   $$F_{\text{sar}} = \text{ReLU}\left(\text{GN}_4\left(W_{\text{sar}} * X_{\text{sar}}\right)\right) \in \mathbb{R}^{B \times 16 \times H \times W}$$
   where $W_{\text{sar}} \in \mathbb{R}^{16 \times 2 \times 3 \times 3}$.

3. **Cross-Modal Concatenation:**
   The two latent representations are concatenated along the channel dimension:
   $$F_{\text{cat}} = \left[ F_{\text{sar}} \,\|\, F_{\text{opt}} \right] \in \mathbb{R}^{B \times 32 \times H \times W}$$

4. **Non-Linear Cross-Modal Fusion:**
   A dedicated convolutional layer processes the stacked representations, allowing cross-modal feature blending:
   $$F_{\text{fused}} = \text{ReLU}\left(\text{GN}_4\left(W_{\text{fusion}} * F_{\text{cat}}\right)\right) \in \mathbb{R}^{B \times 32 \times H \times W}$$
   where $W_{\text{fusion}} \in \mathbb{R}^{32 \times 32 \times 3 \times 3}$.

5. **Backbone Ingestion:**
   $F_{\text{fused}}$ is passed into `self.backbone(F_fused)`, which has the **exact same architecture and weights dimension** as the optical baseline E1.

---

### 2.4 Justification: Why Hybrid Early Feature-Level Fusion?

The choice of Hybrid Early Feature-Level Fusion is supported by four compelling theoretical and empirical arguments:

#### Justification 1: Asymmetric Physical Domains
- Optical data represents **spectral photon reflectance** ($\rho \in [0, 1]$) governed by chemical absorption features (chlorophyll absorption in red/blue, water absorption in SWIR, cellular scatter in NIR).
- SAR data represents **electromagnetic backscatter coefficient** ($\sigma^0$ in dB) governed by geometric structure, surface dielectric constants, and volumetric scattering.
- **Why Naive Concatenation Fails:** A direct convolution on raw $[13 + 2]$ channels forces individual convolutional weights to linearly combine raw backscatter values with raw optical reflectance. This creates severe optimization instability because the statistics, gradients, and physical units of SAR and optical data are discordant.
- **How Modality Projection Resolves This:** The two separate projections ($W_{\text{opt}}$ and $W_{\text{sar}}$) allow each sensor stream to adaptively normalize and map its physical domain into a normalized, zero-centered feature manifold before spatial fusion occurs.

#### Justification 2: Scientific Parity & Confounding Control
- A central objective of the research is to isolate the **contribution of SAR information**, not the contribution of network capacity.
- If E2 utilized a multi-stage dual encoder (mid-level fusion) or transformer cross-attention modules, E2 would possess 3.5M–5.0M parameters compared to E1’s 1.96M parameters. Any observed improvement in E2 could then be dismissed by peer reviewers as merely the result of higher capacity.
- With ATMOS's design:
  $$\text{Parameters}(E1) = 1,960,845$$
  $$\text{Parameters}(E2) = 1,968,541$$
  $$\Delta = +7,696 \text{ parameters } (+0.39\%)$$
  Both networks share identical depth, channel capacities, receptive fields, and skip-connection routing. The empirical performance difference is strictly attributable to the SAR information stream.

#### Justification 3: High-Frequency Structural Guidance at Early Scales
- Clouds obliterate high-frequency spatial boundaries (field borders, coastlines, roads, building outlines) in the optical channels.
- SAR microwaves penetrate clouds and capture sharp land-cover boundaries at 10m native spatial resolution.
- By fusing at the input resolution ($256 \times 256$), the sharp structural boundaries provided by SAR are directly encoded into the first encoder stage (`enc1`).
- Through U-Net skip connections (`enc1 -> dec1`), these high-resolution structural features bypass the spatial bottleneck and are directly available during final image reconstruction. This explains why E2 achieves a statistically significant improvement in **Structural Similarity (SSIM)** ($p = 0.0021$).

#### Justification 4: Computational Efficiency & Inference Latency
- Complex attention mechanisms scale quadratically with token sequence length ($O(N^2) = O((H \cdot W)^2)$), which for a $256 \times 256$ tile is $(65,536)^2 \approx 4.29 \times 10^9$ operations per layer.
- Convolutional early fusion scales linearly ($O(H \cdot W \cdot C)$), requiring less than 250 milliseconds per scene on a standard GPU and under 1.5 seconds on CPU. This enables responsive real-time inference in the interactive web application.

---

## 3. Deep Feature Extraction Pipeline (U-Net Backbone)

Both Model E1 and Model E2 utilize an identical, custom-engineered **U-Net Encoder-Decoder Backbone** designed specifically for multispectral Earth observation imagery.

### 3.1 The Double-Convolution Block (`ConvBlock`)

The fundamental building block of the backbone is the `ConvBlock`:

$$\text{ConvBlock}(C_{\text{in}}, C_{\text{out}}) = \text{Conv2d}(3\times3) \to \text{GroupNorm}(g) \to \text{ReLU} \to \text{Conv2d}(3\times3) \to \text{GroupNorm}(g) \to \text{ReLU}$$

```mermaid
graph LR
    Input["Input: [B, Cin, H, W]"] --> Conv1["Conv2d(Cin -> Cout, k=3, p=1, bias=False)"]
    Conv1 --> GN1["GroupNorm(g, Cout)"]
    GN1 --> ReLU1["ReLU(inplace=True)"]
    ReLU1 --> Conv2["Conv2d(Cout -> Cout, k=3, p=1, bias=False)"]
    Conv2 --> GN2["GroupNorm(g, Cout)"]
    GN2 --> ReLU2["ReLU(inplace=True)"]
    ReLU2 --> Output["Output: [B, Cout, H, W]"]
```

#### Why Group Normalization (`GroupNorm`) Instead of Batch Normalization (`BatchNorm`)?
In standard computer vision, `BatchNorm` is ubiquitous. However, in satellite remote sensing:
1. Multispectral imagery contains 13–15 channels at $256 \times 256$, which consumes substantial GPU VRAM during training.
2. Consequently, training batch sizes are constrained to small values ($B = 4$ or $B = 8$).
3. `BatchNorm` estimates batch mean $\mu_B$ and batch variance $\sigma^2_B$. When $B < 16$, the noise in batch statistics increases dramatically, causing gradient degradation and validation loss oscillation.
4. `GroupNorm` divides the $C$ channels into $G = 4$ groups and normalizes across spatial dimensions $(H, W)$ and group channels **independently for each individual sample**:
   $$\mu_{i, g} = \frac{1}{(C/G)HW} \sum_{c \in S_g} \sum_{h=1}^H \sum_{w=1}^W x_{i, c, h, w}$$
5. As a result, GroupNorm performance is **completely invariant to batch size**, providing rock-solid convergence across single-scene inference and multi-scene training.

---

### 3.2 Hierarchical Multi-Scale Feature Progression

The backbone establishes a 4-level spatial pyramid:

| Stage | Module Name | Input Resolution | Input Channels | Output Resolution | Output Channels | Receptive Field Growth |
|---|---|:---:|:---:|:---:|:---:|---|
| **Input Ingestion** | `input_proj` (E1) / `fusion` (E2) | $256 \times 256$ | 13 (E1) / 32 (E2) | $256 \times 256$ | 32 | $3 \times 3$ pixels (30m) |
| **Encoder 1** | `enc1` | $256 \times 256$ | 32 | $256 \times 256$ | 32 | $7 \times 7$ pixels (70m) |
| **Downsample 1** | `pool1` (MaxPool2d) | $256 \times 256$ | 32 | $128 \times 128$ | 32 | Spatial decimation ($2\times$) |
| **Encoder 2** | `enc2` | $128 \times 128$ | 32 | $128 \times 128$ | 64 | $15 \times 15$ pixels (150m) |
| **Downsample 2** | `pool2` (MaxPool2d) | $128 \times 128$ | 64 | $64 \times 64$ | 64 | Spatial decimation ($4\times$) |
| **Encoder 3** | `enc3` | $64 \times 64$ | 64 | $64 \times 64$ | 128 | $31 \times 31$ pixels (310m) |
| **Downsample 3** | `pool3` (MaxPool2d) | $64 \times 64$ | 128 | $32 \times 32$ | 128 | Spatial decimation ($8\times$) |
| **Bottleneck** | `bottleneck` | $32 \times 32$ | 128 | $32 \times 32$ | 256 | $63 \times 63$ pixels (630m footprint) |
| **Upsample 3** | `up3` (Bilinear) | $32 \times 32$ | 256 | $64 \times 64$ | 256 | Bilinear interpolation ($2\times$) |
| **Decoder 3** | `dec3` (`[up3, enc3]`) | $64 \times 64$ | $256 + 128 = 384$ | $64 \times 64$ | 128 | Feature synthesis at $64 \times 64$ |
| **Upsample 2** | `up2` (Bilinear) | $64 \times 64$ | 128 | $128 \times 128$ | 128 | Bilinear interpolation ($2\times$) |
| **Decoder 2** | `dec2` (`[up2, enc2]`) | $128 \times 128$ | $128 + 64 = 192$ | $128 \times 128$ | 64 | Feature synthesis at $128 \times 128$ |
| **Upsample 1** | `up1` (Bilinear) | $128 \times 128$ | 64 | $256 \times 256$ | 64 | Bilinear interpolation ($2\times$) |
| **Decoder 1** | `dec1` (`[up1, enc1]`) | $256 \times 256$ | $64 + 32 = 96$ | $256 \times 256$ | 32 | Fine-resolution edge synthesis |
| **Final Output** | `final_conv` (Conv2d $1\times1$) | $256 \times 256$ | 32 | $256 \times 256$ | 13 | Full 13-band Sentinel-2 reconstruction |

---

## 4. Methodology: Preprocessing, Objective Loss, and Evaluation

### 4.1 Sensor Data Preprocessing & Physical Units

Implemented in `phase1_research/data_pipeline/dataset.py`:

#### 1. Sentinel-2 Optical Data:
- **Raw Input:** 13 Top-of-Atmosphere (TOA) reflectance bands:
  `[B01, B02, B03, B04, B05, B06, B07, B08, B8A, B09, B10, B11, B12]`
- **Scaling:** Digital Numbers ($DN$) are scaled by the standard Copernicus factor $10,000$:
  $$X_{\text{opt\_norm}} = \frac{\text{clip}(DN, 0, 10000)}{10000.0} \in [0.0, 1.0]$$
- **Physical Inversion:** To write valid GeoTIFFs, the output is deprocessed via $DN = \text{round}(\hat{Y} \times 10000.0)$, clamped to $[0, 10000]$ as unsigned 16-bit integers (`uint16`).

#### 2. Sentinel-1 SAR Data:
- **Raw Input:** Calibrated Ground Range Detected (GRD) backscatter in Decibels (dB) for VV (vertical transmit/vertical receive) and VH (vertical transmit/horizontal receive).
- **Independent Decibel Normalization:**
  - **VV Channel:** Backscatter is clipped to $[-25.0\text{ dB}, 0.0\text{ dB}]$ and linearly scaled:
    $$\text{norm\_VV} = \frac{\text{clip}(\sigma^0_{\text{VV}}, -25.0, 0.0) - (-25.0)}{25.0} \in [0.0, 1.0]$$
  - **VH Channel:** Cross-polarized backscatter is naturally weaker than co-polarized backscatter by 7–10 dB. It is clipped to $[-32.5\text{ dB}, 0.0\text{ dB}]$ and scaled:
    $$\text{norm\_VH} = \frac{\text{clip}(\sigma^0_{\text{VH}}, -32.5, 0.0) - (-32.5)}{32.5} \in [0.0, 1.0]$$

---

### 4.2 Objective Loss Formulation

Models are trained using the **Target-Clear Masked L1 Loss**:

$$\mathcal{L}_{\text{masked\_L1}}(Y_{\text{pred}}, Y_{\text{target}}, M_{\text{target\_valid}}) = \frac{\sum_{c=1}^{13} \sum_{i=1}^H \sum_{j=1}^W M_{\text{target\_valid}}(i, j) \cdot |Y_{\text{pred}}(c, i, j) - Y_{\text{target}}(c, i, j)|}{\sum_{c=1}^{13} \sum_{i=1}^H \sum_{j=1}^W M_{\text{target\_valid}}(i, j)}$$

#### Why Masked L1 Instead of L2 (MSE)?
1. **Edge Sharpness:** L2 loss computes squared errors $(y - \hat{y})^2$, which heavily penalizes large outliers and forces the network toward the conditional spatial mean $\mathbb{E}[Y | X]$. In satellite imagery, this results in blurry boundaries and smeared urban textures. L1 loss preserves sharp gradients and high-frequency details.
2. **Robustness to Temporal Ground Changes:** Because the target reference image is acquired on a nearby clear date (temporal gap of days/weeks), phenological growth or harvesting can cause legitimate ground changes. L1 loss provides linear, robust error gradients rather than quadratic sensitivity to temporal shift outliers.

#### Why Mask by $M_{\text{target\_valid}}$ Across the Full Scene?
The loss is computed over all pixels that are **clear in the target image**:
$$M_{\text{target\_valid}}(x, y) = (\text{target\_clouds} == 0) \land (\text{target\_shadows} == 0) \land \text{isfinite}(Y_{\text{target}})$$
- **Penalizing Hallucination in Clear Regions:** Computing the loss across all clear ground pixels ensures the model does not alter, blur, or distort regions that were already clear in the cloudy input image.
- **Numerical Stability:** It prevents division-by-zero during training on scenes with low cloud fraction.

---

### 4.3 Rigorous Scientific Evaluation Methodology

To evaluate whether Model E2 represents a statistically significant advance over Model E1, ATMOS adheres to strict scientific protocols:

1. **Strict Data Partitioning (Zero Overlap):**
   - 82 total Scenes in the Phase 14G benchmark:
     - **Training:** 50 scenes (250 GeoTIFFs)
     - **Primary Validation:** 10 scenes (50 GeoTIFFs)
     - **Secondary Validation:** 7 scenes (35 GeoTIFFs)
     - **Held-Out Fresh Test:** 15 scenes (75 GeoTIFFs)
   - Zero spatial overlap exists between the test cohort and any training or validation tiles.

2. **Primary and Secondary Metrics:**
   - **Masked L1** (Mean Absolute Error on clear-sky valid pixels across 13 bands)
   - **Masked MSE** (Mean Squared Error across 13 bands)
   - **Masked PSNR** (Peak Signal-to-Noise Ratio in dB across 13 bands)
   - **Masked SSIM** (Structural Similarity Index Measure across 13 bands)
   - **RGB PSNR** & **RGB SSIM** (computed specifically on bands B04, B03, B02)

3. **Statistical Hypothesis Testing:**
   For each metric $m$, paired differences are computed for every test scene $i \in \{1, \dots, 15\}$:
   $$d_i = m(E2_i) - m(E1_i)$$
   Two complementary statistical tests are conducted:
   - **Paired Two-Tailed Student's $t$-test** (degrees of freedom $\text{df} = 14$): tests whether the mean paired difference differs from zero under normality assumptions.
   - **Wilcoxon Signed-Rank Test** (non-parametric): tests whether the median paired difference differs from zero without assuming a Gaussian distribution.
   - **Bonferroni Multiple-Testing Correction:** To guard against Family-Wise Error Rate across the 4 primary metrics, the significance threshold is adjusted:
     $$\alpha_{\text{corrected}} = \frac{0.05}{4} = 0.0125$$

---

## 5. Authoritative Experimental Results

The authoritative Phase 14G held-out evaluation ($N = 15$ test scenes, 981,804 valid spatial pixels, 12,763,452 multi-band elements) yielded the following empirical findings:

| Evaluation Metric | E1 Baseline (Optical-Only) | E2 Fusion (Multimodal SAR-Optical) | Absolute Delta ($\Delta$) | Relative Improvement (%) | Paired $t$-test ($p$-value) | Wilcoxon ($p$-value) | Statistically Significant? |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **Masked L1** $\downarrow$ | 0.0436 | **0.0401** | -0.0035 | **+8.03%** | $p = 0.2229$ | $p = 0.3028$ | No ($p > 0.0125$) |
| **Masked MSE** $\downarrow$ | 0.007626 | **0.006325** | -0.001301 | **+17.06%** | $p = 0.1840$ | $p = 0.3028$ | No ($p > 0.0125$) |
| **Masked PSNR** $\uparrow$ | 28.53 dB | **29.58 dB** | +1.05 dB | **+3.68%** | $p = 0.1034$ | $p = 0.0833$ | No ($p > 0.0125$) |
| **Masked SSIM** $\uparrow$ | 0.8173 | **0.8659** | +0.0486 | **+5.95%** | $\mathbf{p = 0.0021}$ | $\mathbf{p = 0.0015}$ | **YES ($\mathbf{p < 0.0125}$)** |
| **RGB PSNR** $\uparrow$ | 26.24 dB | **26.79 dB** | +0.55 dB | +2.10% | $p = 0.3586$ | $p = 0.4887$ | No |
| **RGB SSIM** $\uparrow$ | 0.8601 | **0.8687** | +0.0086 | +1.00% | $p = 0.6361$ | $p = 0.4543$ | No |

### Scientific Interpretation:
1. **The Primary Benefit of SAR is Structural, Not Radiometric:**
   The single metric demonstrating conclusive, statistically significant improvement ($p = 0.0021 \ll 0.0125$) is **Masked SSIM**. While SAR assists radiometric restoration (reducing MSE by 17.06% and L1 by 8.03%), high inter-scene variance prevents those radiometric gains from reaching statistical significance at $N = 15$.
2. **Why SSIM Reaches Significance:**
   SAR microwave backscatter provides cloud-penetrating edge maps, texture distributions, and topographic surface boundaries. When the fusion network reconstructs an optical scene, the SAR stream directly informs spatial structure, preventing the structural degradation and blurring characteristic of optical-only synthesis.

---

## 6. End-to-End Repository Implementation Architecture

The repository is modularly architected across three distinct functional phases:

```
ATMOS/
├── phase1_research/                       # Phase 1: Authoritative Research Core
│   ├── models/                            # PyTorch Architecture Definitions
│   │   ├── unet.py                        # ConvBlock, UNetBackbone, OpticalOnlyUNet, MultimodalFusionUNet
│   │   └── __init__.py                    # Exported model interfaces & parameter counters
│   ├── data_pipeline/                     # Sensor Normalization & PyTorch Datasets
│   │   ├── dataset.py                     # AllClearManifestDataset, COG loaders, dB scaling
│   │   └── __init__.py
│   ├── training/                          # Training Loop, Losses, and Metrics
│   │   ├── train.py                       # Checkpoint saving, early stopping, AdamW loop
│   │   ├── loss.py                        # compute_target_clear_l1
│   │   ├── metrics.py                     # compute_masked_psnr, compute_masked_ssim (Kornia)
│   │   └── config.py                      # SHA-256 verifications and hyperparameter registries
│   ├── evaluation/                        # Standalone Scientific Benchmark Pipeline
│   │   └── evaluate.py                    # Frozen evaluation, paired tests, aggregate outputs
│   └── documentation/                     # Research specifications & methodology records
│
├── phase2_inference/                      # Phase 2: Standalone Deployment & CLI
│   ├── run_inference.py                   # Self-contained CLI (GeoTIFF input -> GeoTIFF output)
│   ├── pipeline.py                        # Checkpoint loading, raster validation, tiling
│   └── documentation/INFERENCE_GUIDE.md   # User guide for batch processing
│
├── phase3_atmos_application/              # Phase 3: Interactive Research Platform
│   ├── backend/                           # FastAPI Python REST API
│   │   ├── main.py                        # Application entry point, CORS, static routes
│   │   ├── routes.py                      # /api/health, /api/research/rois, image streaming
│   │   ├── services.py                    # EvaluationDataService (parses CSVs & manifests)
│   │   ├── panel_service.py               # Dynamic 5-panel PNG rasterizer & error map generator
│   │   └── config.py                      # Dedicated port 8008, path bindings, sys.path auto-injection
│   └── frontend/                          # React + TypeScript + Vite + Tailwind CSS
│       ├── src/
│       │   ├── pages/                     # LandingPage, OverviewPage, LabPage, EvaluationPage, DatasetPage
│       │   ├── components/                # Sidebar, TopBar, ImagePanel, SwipeSlider
│       │   └── services/api.ts            # Axios HTTP client connecting to backend
│       └── vite.config.ts                 # Proxies /api -> http://127.0.0.1:8008
│
├── artifacts/                             # Authoritative Research Artifacts
│   ├── checkpoints/                       # Frozen PyTorch model weights (.pt)
│   ├── evaluation_results/                # per_roi_metrics.csv, evaluation_summary.json
│   └── visualizations/                    # 16 publication figures (300 DPI PNG & SVG)
│
├── start_atmos.bat                        # Turnkey Windows 1-Click Launch Script
└── start_atmos.ps1                        # Turnkey PowerShell Launch Script
```

---

## 7. Summary of Key Architectural Decisions

| Decision Area | Architectural Choice | Alternative Considered | Technical Justification |
|---|---|---|---|
| **Fusion Type** | Early Feature-Level Hybrid Fusion | Naive Raw Stacking / Cross-Attention | Accommodates domain asymmetry; provides early edge guidance; maintains strict parameter parity (+0.39%). |
| **Backbone** | 4-Stage Encoder-Decoder U-Net | ResNet-50 / Vision Transformer | Proven spatial reconstruction; skip connections propagate high-resolution SAR features directly to output. |
| **Normalization** | Group Normalization (groups=4) | Batch Normalization | Invariant to small batch sizes ($B=4$); avoids noisy batch statistics during multi-band tensor training. |
| **Upsampling** | Bilinear Interpolation ($2\times$) | ConvTranspose2d (Transposed Conv) | Eliminates checkerboard artifacts common to transposed convolutions in generative reconstruction tasks. |
| **Loss Function** | Whole-Scene Masked L1 | Unmasked L2 / MSE | Preserves sharp edge gradients; penalizes hallucinations in clear ground regions; avoids outlier sensitivity. |
| **Output Layer** | $1\times1$ Convolution ($32 \to 13$) | Multi-head regression | Computes linear spectral combinations across reconstructed features into all 13 Sentinel-2 bands simultaneously. |
| **API Architecture** | FastAPI + Static Caching | Pure In-Memory Rendering | Sub-15ms response times for metadata; on-demand dynamic rasterization for 256x256 PNG channel inspection. |
| **Port Allocation** | Dedicated Port `8008` | Default Port `8000` | Avoids socket collisions with host hypervisors (Docker Desktop, WSL relay) on Windows environments. |

