#!/usr/bin/env python3
"""ATMOS Phase 2 Standalone Production Geospatial Inference CLI.

This command-line utility executes end-to-end cloud removal inference on arbitrary-sized
satellite scenes (Sentinel-2 multispectral optical imagery and optional Sentinel-1 SAR).

Key Capabilities:
  1. Large-Scene Processing: Employs a sliding-window tiler (default: 256x256 tiles) to process
     scenes of arbitrary spatial dimensions without GPU Out-Of-Memory (OOM) errors.
  2. Boundary Seam Elimination: Utilizes 2D Hann (Hanning) window overlap blending (default: 50%
     stride overlap) to smoothly blend neighboring tile predictions, eliminating grid line artifacts.
  3. Geospatial Metadata Preservation: Automatically extracts, maintains, and reattaches native
     Coordinate Reference Systems (CRS) and affine geotransform matrices via GDAL / Rasterio.
  4. Dual Radiometric Export:
     - 32-bit floating-point GeoTIFFs storing normalized surface reflectance [0.0, 1.0].
     - 16-bit unsigned integer GeoTIFFs storing scaled Digital Numbers (0 - 10,000 DN) matching
       standard Copernicus Sentinel-2 Level-2A data contracts.
  5. Automated SAR Grid Alignment: Seamlessly reprojects and resamples Sentinel-1 SAR rasters
     to match the optical spatial grid, pixel resolution, and CRS prior to multimodal fusion.
"""

from __future__ import annotations

# ==============================================================================
# Environment & Path Configuration
# ==============================================================================
import sys
from pathlib import Path

# Ensure repository root is on sys.path so internal packages can be imported
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

# ==============================================================================
# Standard Library Imports
# ==============================================================================
import argparse
import json
from typing import Dict, List, Optional

# ==============================================================================
# Third-Party Scientific & Deep Learning Libraries
# ==============================================================================
import numpy as np
import torch

# ==============================================================================
# Internal ATMOS Phase 2 Geospatial & Inference Modules
# ==============================================================================
# Geospatial I/O: GeoTIFF reading/writing, RGB preview generation, band metadata
from phase2_inference.geospatial import (
    read_geotiff,
    write_geotiff,
    export_rgb_preview,
    BAND_NAMES_13,
)
# Preprocessing: Sensor normalization, linear-to-dB conversion, CRS grid alignment
from phase2_inference.preprocessing import (
    validate_and_normalize_optical,
    validate_and_normalize_sar,
    match_sar_to_optical_grid,
    denormalize_optical_to_dn,
)
# High-throughput sliding-window neural inference engine with overlap blending
from phase2_inference.inference import CloudRemovalPredictor


# ==============================================================================
# 1. Command-Line Argument Parser Definition
# ==============================================================================
def parse_args() -> argparse.Namespace:
    """Configures and parses command-line arguments for satellite inference.

    Returns:
        argparse.Namespace object populated with user-specified or default flags.
    """
    parser = argparse.ArgumentParser(
        description="ATMOS Satellite Imagery Cloud Removal: Large-Scale Multispectral Inference CLI"
    )

    # --------------------------------------------------------------------------
    # Input Satellite Imagery Flags
    # --------------------------------------------------------------------------
    parser.add_argument(
        "--input-s2",
        type=str,
        required=True,
        help="Path to 13-band Sentinel-2 Level-1C/Level-2A multispectral GeoTIFF raster.",
    )
    parser.add_argument(
        "--input-s1",
        type=str,
        default=None,
        help="Path to 2-band Sentinel-1 SAR GeoTIFF raster (VV, VH polarizations; required for E2).",
    )
    parser.add_argument(
        "--sar-units",
        type=str,
        choices=["linear", "db"],
        default=None,
        help="Radiometric units of input Sentinel-1 SAR raster ('linear' power/amplitude or 'db'). "
             "Mandatory when --input-s1 is supplied.",
    )

    # --------------------------------------------------------------------------
    # Model Selection Flags
    # --------------------------------------------------------------------------
    parser.add_argument(
        "--model",
        type=str,
        choices=["e1", "e2", "both", "auto"],
        default="auto",
        help="Model architecture mode: 'e1' (Optical-Only baseline), 'e2' (Multimodal SAR-Optical fusion), "
             "'both' (runs both models for side-by-side comparison), or 'auto' (selects 'e2' if SAR provided, else 'e1').",
    )
    parser.add_argument(
        "--checkpoint-e1",
        type=str,
        default="artifacts/checkpoints/phase14g_e1_optical_only_e1_best.pt",
        help="Path to trained PyTorch checkpoint for Experiment E1 (Optical-Only U-Net).",
    )
    parser.add_argument(
        "--checkpoint-e2",
        type=str,
        default="artifacts/checkpoints/phase14g_e2_multimodal_fusion_e2_best.pt",
        help="Path to trained PyTorch checkpoint for Experiment E2 (Multimodal Early Fusion U-Net).",
    )

    # --------------------------------------------------------------------------
    # Output Directory & Product Export Flags
    # --------------------------------------------------------------------------
    parser.add_argument(
        "--output-dir",
        type=str,
        required=True,
        help="Target directory where reconstructed GeoTIFFs, previews, and metadata will be saved.",
    )
    parser.add_argument(
        "--export-dn",
        action="store_true",
        help="Also export a 16-bit unsigned integer Digital Number (0 - 10,000 DN) GeoTIFF for GIS compatibility.",
    )
    parser.add_argument(
        "--save-png",
        action="store_true",
        help="Generate true-color (RGB B04-B03-B02) 8-bit PNG quick-look visual previews with 2%%-98%% contrast stretching.",
    )

    # --------------------------------------------------------------------------
    # Sliding-Window Tiling & Blending Flags
    # --------------------------------------------------------------------------
    parser.add_argument(
        "--tile-size",
        type=int,
        default=256,
        help="Sliding-window tile dimension in pixels (default: 256 for 256x256 patches).",
    )
    parser.add_argument(
        "--stride",
        type=int,
        default=128,
        help="Sliding-window step stride in pixels (default: 128, providing 50%% spatial overlap).",
    )
    parser.add_argument(
        "--blend",
        type=str,
        choices=["hann", "linear", "center-crop", "none"],
        default="hann",
        help="Mathematical 2D window weighting function for blending tile overlaps (default: 'hann').",
    )

    # --------------------------------------------------------------------------
    # Hardware Execution Flag
    # --------------------------------------------------------------------------
    parser.add_argument(
        "--device",
        type=str,
        default="auto",
        help="PyTorch execution device: 'cuda:0', 'cpu', or 'auto' (automatically selects GPU if available).",
    )

    return parser.parse_args()


# ==============================================================================
# 2. Main CLI Execution Pipeline
# ==============================================================================
def run_cli() -> None:
    """Orchestrates the complete Phase 2 production inference workflow."""
    args = parse_args()
    repo_root = Path(__file__).resolve().parent.parent

    # --------------------------------------------------------------------------
    # Step 1: Resolve Model Execution Mode
    # --------------------------------------------------------------------------
    # In 'auto' mode, automatically select multimodal E2 if SAR is provided, otherwise E1
    if args.model == "auto":
        model_selection = "e2" if args.input_s1 else "e1"
    else:
        model_selection = args.model

    # Validate that SAR arguments are provided if E2 or both models are requested
    if model_selection in ("e2", "both"):
        if not args.input_s1:
            raise ValueError(
                f"Model mode '{model_selection}' requires co-registered Sentinel-1 SAR input. "
                f"Please specify --input-s1 <path/to/sar.tif>."
            )
        if not args.sar_units:
            raise ValueError(
                "When supplying Sentinel-1 SAR imagery (--input-s1), you must explicitly specify "
                "the input radiometric units via --sar-units as 'linear' or 'db'."
            )

    # Prepare output directory
    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("ATMOS Phase 2: Production Satellite Imagery Cloud Removal")
    print("=" * 70)
    print(f"Optical Input (S2): {args.input_s2}")
    if args.input_s1:
        print(f"SAR Input (S1):     {args.input_s1} (units: {args.sar_units})")
    print(f"Model Selection:    {model_selection.upper()}")
    print(f"Tiling Strategy:    Tile Size={args.tile_size}x{args.tile_size}, Stride={args.stride}px, Blend='{args.blend}'")
    print(f"Output Directory:   {output_dir}")
    print("=" * 70)

    # --------------------------------------------------------------------------
    # Step 2: Ingest & Preprocess Sentinel-2 Optical Raster
    # --------------------------------------------------------------------------
    s2_path = Path(args.input_s2)
    if not s2_path.is_file():
        # Attempt resolution relative to repository root if relative path passed
        s2_path = repo_root / args.input_s2
        if not s2_path.is_file():
            raise FileNotFoundError(f"Input Sentinel-2 optical file not found: {args.input_s2}")

    # Read multi-band GeoTIFF array [C, H, W] and raster metadata profile
    raw_optical, opt_profile = read_geotiff(s2_path)
    
    # Radiometric normalization: converts raw Digital Numbers (DN) to surface reflectance [0.0, 1.0]
    norm_optical, opt_stats = validate_and_normalize_optical(
        raw_optical, nodata_value=opt_profile.get("nodata")
    )
    print(f"\n[1/5] Ingested Sentinel-2 Optical Raster:")
    print(f"      Dimensions: {raw_optical.shape[0]} bands x {raw_optical.shape[1]}H x {raw_optical.shape[2]}W")
    print(f"      CRS:        {opt_profile.get('crs')}")
    print(f"      Resolution: {opt_profile.get('transform')[0]:.2f}m x {-opt_profile.get('transform')[4]:.2f}m")
    print(f"      Normalized: Dynamic range scaled to [0.0, 1.0] (clipped low: {opt_stats['fraction_clipped_low']:.4f}, high: {opt_stats['fraction_clipped_high']:.4f})")

    # --------------------------------------------------------------------------
    # Step 3: Ingest, Reproject & Preprocess Sentinel-1 SAR Raster (if provided)
    # --------------------------------------------------------------------------
    norm_sar = None
    if args.input_s1:
        s1_path = Path(args.input_s1)
        if not s1_path.is_file():
            s1_path = repo_root / args.input_s1
            if not s1_path.is_file():
                raise FileNotFoundError(f"Input Sentinel-1 SAR file not found: {args.input_s1}")

        raw_sar, sar_profile = read_geotiff(s1_path)
        print(f"\n[2/5] Ingested Sentinel-1 SAR Raster:")
        print(f"      Dimensions: {raw_sar.shape[0]} polarizations x {raw_sar.shape[1]}H x {raw_sar.shape[2]}W")
        print(f"      CRS:        {sar_profile.get('crs')}")

        # Spatial alignment: reprojects & resamples SAR to match Sentinel-2 grid and bounding box
        aligned_sar, aligned_profile = match_sar_to_optical_grid(
            raw_sar, sar_profile, opt_profile
        )

        # Radiometric normalization: linear-to-dB conversion and channel-specific clipping
        # (VV: [-25, +5] dB -> [0, 1]; VH: [-32, +5] dB -> [0, 1])
        norm_sar, sar_stats = validate_and_normalize_sar(
            aligned_sar, sar_units=args.sar_units, nodata_value=aligned_profile.get("nodata")
        )
        print(f"      Aligned:    Resampled to match optical spatial grid ({norm_sar.shape})")
        print(f"      Normalized: Converted to dB & normalized to [0.0, 1.0] (Input units: {args.sar_units})")

    # --------------------------------------------------------------------------
    # Step 4: Resolve Checkpoints & Instantiate Neural Predictor
    # --------------------------------------------------------------------------
    ckpt_e1 = Path(args.checkpoint_e1)
    if not ckpt_e1.is_file():
        ckpt_e1 = repo_root / args.checkpoint_e1
    ckpt_e2 = Path(args.checkpoint_e2)
    if not ckpt_e2.is_file():
        ckpt_e2 = repo_root / args.checkpoint_e2

    load_e1 = model_selection in ("e1", "both")
    load_e2 = model_selection in ("e2", "both")

    print(f"\n[3/5] Instantiating Deep Learning Predictor Engine...")
    predictor = CloudRemovalPredictor(
        checkpoint_e1=ckpt_e1 if load_e1 else None,
        checkpoint_e2=ckpt_e2 if load_e2 else None,
        device=args.device,
        tile_size=args.tile_size,
        stride=args.stride,
        blend_mode=args.blend,
    )

    models_to_run = []
    if load_e1:
        models_to_run.append("e1")
    if load_e2:
        models_to_run.append("e2")

    manifest_outputs: Dict[str, str] = {}

    # Optional: Export true-color RGB visual preview of the input cloudy scene
    if args.save_png:
        cloudy_png_path = output_dir / "input_cloudy_preview.png"
        export_rgb_preview(cloudy_png_path, norm_optical, title="Input Cloudy Sentinel-2 (TOA RGB)")
        manifest_outputs["input_cloudy_preview"] = str(cloudy_png_path)
        print(f"      Exported input cloudy RGB preview: {cloudy_png_path.name}")

    # --------------------------------------------------------------------------
    # Step 5: Execute Sliding-Window Tiled Inference & Product Export
    # --------------------------------------------------------------------------
    print(f"\n[4/5] Executing Neural Reconstruction...")
    for m in models_to_run:
        model_label = "Optical-Only Baseline (E1)" if m == "e1" else "Multimodal SAR-Optical Fusion (E2)"
        print(f"\n  ---> Running Model: {model_label}")
        
        # Executes sliding-window prediction with 2D Hann window weighting across overlapping tiles
        pred_norm = predictor.predict_raster(norm_optical, norm_sar, model_name=m)

        # 5a. Export 32-bit floating-point reflectance GeoTIFF [13, H, W]
        tif_filename = f"atmos_{m}_reconstructed_reflectance.tif"
        tif_path = output_dir / tif_filename
        write_geotiff(
            path=tif_path,
            data=pred_norm,
            profile=opt_profile,
            band_names=BAND_NAMES_13,
            dtype=np.float32,
        )
        print(f"       Saved 32-bit Float GeoTIFF: {tif_filename}")
        manifest_outputs[f"{m}_reflectance_geotiff"] = str(tif_path)

        # 5b. Export 16-bit integer Digital Number (DN) GeoTIFF [13, H, W] if requested
        if args.export_dn:
            dn_data = denormalize_optical_to_dn(pred_norm)
            dn_filename = f"atmos_{m}_reconstructed_dn.tif"
            dn_path = output_dir / dn_filename
            write_geotiff(
                path=dn_path,
                data=dn_data,
                profile=opt_profile,
                band_names=BAND_NAMES_13,
                dtype=np.uint16,
            )
            print(f"       Saved 16-bit Integer DN GeoTIFF: {dn_filename}")
            manifest_outputs[f"{m}_dn_geotiff"] = str(dn_path)

        # 5c. Export true-color RGB visual PNG preview if requested
        if args.save_png:
            png_filename = f"atmos_{m}_reconstructed_preview.png"
            png_path = output_dir / png_filename
            title = f"ATMOS {m.upper()} Cloud Removal Reconstruction"
            export_rgb_preview(png_path, pred_norm, title=title)
            print(f"       Saved Visual RGB Preview PNG: {png_filename}")
            manifest_outputs[f"{m}_rgb_preview"] = str(png_path)

    # --------------------------------------------------------------------------
    # Step 6: Atomic Run Metadata Persistence
    # --------------------------------------------------------------------------
    print(f"\n[5/5] Generating Run Telemetry & Manifest...")
    run_meta = {
        "status": "SUCCESS",
        "input_s2": str(s2_path),
        "input_s1": str(args.input_s1) if args.input_s1 else None,
        "sar_units": args.sar_units,
        "models_evaluated": models_to_run,
        "tiling": {
            "tile_size": args.tile_size,
            "stride": args.stride,
            "blend": args.blend,
        },
        "outputs": manifest_outputs,
    }
    meta_path = output_dir / "inference_metadata.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(run_meta, f, indent=2)

    print(f"      Run metadata saved to: {meta_path.name}")
    print("\n" + "=" * 70)
    print("Inference completed successfully!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    run_cli()
