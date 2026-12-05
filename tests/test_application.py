"""Integration tests for ATMOS Phase 3 FastAPI Application."""

import pytest
from fastapi.testclient import TestClient

from phase3_atmos_application.backend.main import app
from phase3_atmos_application.backend.config import AUTHORITATIVE_TEST_ROIS

client = TestClient(app)


def test_app_root():
    """Verify application discovery root endpoint."""
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["platform"] == "ATMOS"
    assert data["status"] == "online"


def test_app_health():
    """Verify health endpoint reporting system and artifact status."""
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["eval_artifacts_ready"] is True
    assert data["authoritative_roi_count"] == 15


def test_research_summary():
    """Verify research summary returns exact authoritative results."""
    res = client.get("/api/research/summary")
    assert res.status_code == 200
    data = res.json()
    assert data["split"] == "test"
    assert data["evaluated_roi_count"] == 15

    # Check that exact Student's t-test p-values are reported
    stat_test = data.get("paired_statistical_tests", {})
    assert "masked_ssim" in stat_test
    # SSIM p-value should be exact Student's t (0.002101)
    assert pytest.approx(stat_test["masked_ssim"]["paired_t_p_value"], abs=1e-4) == 0.002101
    assert pytest.approx(stat_test["masked_ssim"]["wilcoxon_p_value"], abs=1e-4) == 0.001526


def test_list_rois():
    """Verify list of 15 test ROIs."""
    res = client.get("/api/research/rois")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 15
    for r in data:
        assert r["roi_id"] in AUTHORITATIVE_TEST_ROIS


def test_roi_detail_and_panels():
    """Verify ROI detail and panel retrieval for roi206315."""
    roi_id = "roi206315"
    res = client.get(f"/api/research/roi/{roi_id}")
    assert res.status_code == 200
    data = res.json()
    assert data["roi_id"] == roi_id

    # Panels endpoint
    res_panels = client.get(f"/api/research/roi/{roi_id}/panels")
    assert res_panels.status_code == 200
    panels_data = res_panels.json()
    assert panels_data["roi_id"] == roi_id
    assert "panels" in panels_data
    assert len(panels_data["panels"]) >= 5


def test_dataset_overview():
    """Verify dataset split breakdown across all 82 ROIs."""
    res = client.get("/api/research/dataset")
    assert res.status_code == 200
    data = res.json()
    assert data["total_roi_count"] == 82
    splits = {s["split"]: s["roi_count"] for s in data["splits"]}
    assert splits["train"] == 50
    assert splits["primary_validation"] == 10
    assert splits["secondary_validation"] == 7
    assert splits["held_out_test"] == 15


def test_invalid_roi_returns_404():
    """Verify that querying an unknown ROI ID returns HTTP 404."""
    res = client.get("/api/research/roi/roi_non_existent")
    assert res.status_code == 404
