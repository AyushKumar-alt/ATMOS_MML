# ATMOS Phase 2: Inference & Geospatial Processing Guide

This module provides production-grade, standalone inference capabilities for cloud removal in multispectral Sentinel-2 imagery using pure optical (E1) or multimodal SAR-optical fusion (E2) models.

---

## 1. CLI Usage

The primary entry point is:
```bash
python phase2_inference/run_inference.py [OPTIONS]
```

### Key Arguments

| Argument | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `--input-s2` | `str` | *Required* | Path to input 13-band Sentinel-2 L1C GeoTIFF. |
| `--input-s1` | `str` | `None` | Path to input 2-band Sentinel-1 SAR GeoTIFF (required for E2). |
| `--sar-units` | `str` | `None` | SAR radiometric units: `linear` or `db`. Explicitly required if `--input-s1` is provided. |
| `--model` | `str` | `auto` | Model architecture: `e1`, `e2`, or `both`. |
| `--checkpoint-e1` | `str` | `artifacts/checkpoints/...` | Path to E1 checkpoint `.pt` file. |
| `--checkpoint-e2` | `str` | `artifacts/checkpoints/...` | Path to E2 checkpoint `.pt` file. |
| `--output-dir` | `str` | *Required* | Target directory for output rasters and previews. |
| `--tile-size` | `int` | `256` | Tiling window size in pixels. |
| `--stride` | `int` | `128` | Stride step in pixels (128 = 50% overlap). |
| `--blend` | `str` | `hann` | Blending function: `hann`, `linear`, `center-crop`, or `none`. |
| `--export-dn` | `flag` | `False` | Also export uint16 Digital Number (0-10000 DN) GeoTIFF. |
| `--save-png` | `flag` | `False` | Also export true-color RGB visual preview PNGs. |
| `--device` | `str` | `auto` | Execution device: `cuda:0`, `cpu`, or `auto`. |

---

## 2. Examples

### Running E1 Optical-Only Inference
```bash
python phase2_inference/run_inference.py \
  --input-s2 data/allclear/test/roi206315/roi206315_s2_toa_2022_3_21_median.tif \
  --model e1 \
  --output-dir results/test_roi206315_e1 \
  --save-png \
  --export-dn
```

### Running E2 Multimodal Fusion Inference (with linear SAR)
```bash
python phase2_inference/run_inference.py \
  --input-s2 data/allclear/test/roi206315/roi206315_s2_toa_2022_3_21_median.tif \
  --input-s1 data/allclear/test/roi206315/roi206315_s1_2022_3_22_median.tif \
  --sar-units db \
  --model e2 \
  --output-dir results/test_roi206315_e2 \
  --save-png
```

### Running Both Models for Comparison
```bash
python phase2_inference/run_inference.py \
  --input-s2 data/allclear/test/roi206315/roi206315_s2_toa_2022_3_21_median.tif \
  --input-s1 data/allclear/test/roi206315/roi206315_s1_2022_3_22_median.tif \
  --sar-units db \
  --model both \
  --output-dir results/test_roi206315_both \
  --save-png \
  --export-dn
```

---

## 3. Scientific and Engineering Specifications

1. **Strict 13-Band Multispectral Requirement**:
   Sentinel-2 inputs must contain all 13 spectral bands ordered identically to the AllClear benchmark specification:
   - `B01` (Coastal aerosol, 443 nm)
   - `B02` (Blue, 490 nm)
   - `B03` (Green, 560 nm)
   - `B04` (Red, 665 nm)
   - `B05` (Vegetation Red Edge 1, 705 nm)
   - `B06` (Vegetation Red Edge 2, 740 nm)
   - `B07` (Vegetation Red Edge 3, 783 nm)
   - `B08` (NIR Broad, 842 nm)
   - `B8A` (NIR Narrow, 865 nm)
   - `B09` (Water Vapour, 945 nm)
   - `B10` (SWIR Cirrus, 1375 nm)
   - `B11` (SWIR 1, 1610 nm)
   - `B12` (SWIR 2, 2190 nm)
   *Never invent or synthesize missing multispectral bands using RGB approximations.*

2. **Explicit SAR Radiometric Units**:
   Sentinel-1 backscatter inputs must be declared explicitly as either `linear` ($\sigma^0$) or `db` ($10 \log_{10} \sigma^0$).
   - If `linear`, values are mapped to dB via $10 \log_{10}(\max(\sigma^0, 10^{-7}))$.
   - Normalization boundaries:
     - VV: $\text{clip}(x, -25.0, 0.0) \to [0.0, 1.0]$
     - VH: $\text{clip}(x, -32.5, 0.0) \to [0.0, 1.0]$

3. **Reprojection and Grid Alignment**:
   If Sentinel-1 SAR imagery is provided in a differing CRS, spatial resolution, or bounding box, `alignment.py` automatically reprojects and resamples the SAR raster to the optical reference grid using bilinear interpolation prior to normalization.

4. **Sliding-Window Blending**:
   Large scenes exceeding $256 \times 256$ pixels are processed in tiles. Overlapping predictions are merged using 2D Hann window weighting:
   $$w(x, y) = \sin^2\left(\frac{\pi x}{N-1}\right) \cdot \sin^2\left(\frac{\pi y}{N-1}\right)$$
   This guarantees boundary continuity and completely eliminates border seam artifacts.

