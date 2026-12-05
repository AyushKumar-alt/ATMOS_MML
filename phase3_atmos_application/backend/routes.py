"""FastAPI route definitions for ATMOS research platform."""

import os
from typing import List
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
import torch

from .config import (
    ALLOWED_IMAGE_TYPES,
    AUTHORITATIVE_TEST_ROIS,
    S2_BAND_NAMES,
    SAR_BAND_NAMES,
)
from .panel_service import panel_service
from .schemas import (
    DatasetOverview,
    HealthResponse,
    ResearchSummary,
    ROIDetail,
    ROIListItem,
    ROIPanelsResponse,
)
from .services import data_service

router = APIRouter(prefix="/api", tags=["Research"])


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Return backend health and readiness status."""
    device_name = "cuda" if torch.cuda.is_available() else "cpu"
    if torch.cuda.is_available():
        device_name = f"cuda ({torch.cuda.get_device_name(0)})"

    artifacts_ready = data_service.check_artifacts_ready()

    return HealthResponse(
        status="ok" if artifacts_ready else "degraded",
        service="ATMOS Research API",
        version="1.0.0",
        phase="Phase 14G",
        device=device_name,
        eval_artifacts_ready=artifacts_ready,
        authoritative_roi_count=len(AUTHORITATIVE_TEST_ROIS),
    )


@router.get("/research/summary", response_model=ResearchSummary)
def get_research_summary() -> ResearchSummary:
    """Return authoritative summary of Phase 14G held-out evaluation."""
    try:
        return data_service.get_research_summary()
    except FileNotFoundError as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Evaluation artifacts not accessible: {err}",
        )
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error reading evaluation summary: {err}",
        )


@router.get("/research/rois", response_model=List[ROIListItem])
def list_rois() -> List[ROIListItem]:
    """Return the 15 authoritative fresh-test ROIs with cloud coverage and summary deltas."""
    try:
        return data_service.get_roi_list()
    except FileNotFoundError as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Evaluation artifacts not accessible: {err}",
        )
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error reading per-ROI metrics: {err}",
        )


@router.get("/research/dataset", response_model=DatasetOverview)
def get_dataset_overview() -> DatasetOverview:
    """Return split counts and manifest metadata for the Phase 14G dataset explorer."""
    try:
        return data_service.get_dataset_overview()
    except FileNotFoundError as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Dataset manifests are not accessible: {err}",
        )
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error reading dataset manifests: {err}",
        )


@router.get("/research/roi/{roi_id}", response_model=ROIDetail)
def get_roi_detail(roi_id: str) -> ROIDetail:
    """Return full metrics and metadata for a specific authoritative test ROI."""
    # Prevent path traversal or unapproved ROI requests
    if roi_id not in AUTHORITATIVE_TEST_ROIS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                f"ROI '{roi_id}' is not in the authoritative Phase 14G fresh-test cohort. "
                f"Valid ROIs: {list(AUTHORITATIVE_TEST_ROIS)}"
            ),
        )

    try:
        detail = data_service.get_roi_detail(roi_id)
        if detail is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Metrics not found for ROI '{roi_id}'",
            )
        return detail
    except HTTPException:
        raise
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving ROI details: {err}",
        )


@router.get("/research/roi/{roi_id}/panels", response_model=ROIPanelsResponse)
def get_roi_panels(roi_id: str) -> ROIPanelsResponse:
    """Return image panel metadata and URLs for the interactive 5-panel viewer."""
    if roi_id not in AUTHORITATIVE_TEST_ROIS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ROI '{roi_id}' is not in the authoritative Phase 14G fresh-test cohort.",
        )
    try:
        data = panel_service.get_panels_metadata(roi_id)
        return ROIPanelsResponse(**data)
    except FileNotFoundError as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Image resources are unavailable: {err}",
        )
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error preparing ROI panels: {err}",
        )


@router.get("/research/roi/{roi_id}/image/{image_type}")
def get_roi_panel_image(roi_id: str, image_type: str):
    """Return a single 256x256 PNG panel for the interactive viewer."""
    if roi_id not in AUTHORITATIVE_TEST_ROIS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ROI '{roi_id}' is not in the authoritative Phase 14G fresh-test cohort.",
        )
    if image_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Invalid image type '{image_type}'. Allowed types: {list(ALLOWED_IMAGE_TYPES)}"
            ),
        )

    try:
        img_path = panel_service.get_panel_image_path(roi_id, image_type)
    except FileNotFoundError as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Image resources are unavailable: {err}",
        )
    if img_path is None or not img_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image panel '{image_type}' not found for ROI '{roi_id}'.",
        )

    return FileResponse(
        str(img_path),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.get("/research/roi/{roi_id}/band/{source}/{band_name}")
def get_roi_spectral_band(roi_id: str, source: str, band_name: str):
    """Return a single 256x256 PNG for a specific spectral band (Sentinel-2 or Sentinel-1)."""
    if roi_id not in AUTHORITATIVE_TEST_ROIS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ROI '{roi_id}' is not in the authoritative Phase 14G fresh-test cohort.",
        )

    source_lower = source.lower()
    band_upper = band_name.upper()

    if source_lower == "sar":
        if band_upper not in SAR_BAND_NAMES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid SAR band '{band_name}'. Allowed bands: {list(SAR_BAND_NAMES)}",
            )
    elif source_lower in ["cloudy", "target", "e1", "e2"]:
        if band_upper not in S2_BAND_NAMES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid Sentinel-2 band '{band_name}'. Allowed bands: {list(S2_BAND_NAMES)}",
            )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid band source '{source}'. Allowed sources: ['cloudy', 'target', 'e1', 'e2', 'sar']",
        )

    try:
        img_path = panel_service.get_band_image_path(roi_id, source_lower, band_upper)
    except FileNotFoundError as err:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Image resources are unavailable: {err}",
        )
    if img_path is None or not img_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Band image '{source}/{band_name}' not found for ROI '{roi_id}'.",
        )

    return FileResponse(
        str(img_path),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )
