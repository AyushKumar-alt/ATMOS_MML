"""Automated test suite for ATMOS FastAPI backend."""

import pytest
from fastapi.testclient import TestClient

from phase3_atmos_application.backend.config import AUTHORITATIVE_TEST_ROIS
from phase3_atmos_application.backend.main import app
from phase3_atmos_application.backend.services import EvaluationDataService

client = TestClient(app)


def test_root_endpoint():
    """Verify root discovery endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["platform"] == "ATMOS"
    assert data["status"] == "online"


def test_health_endpoint():
    """Verify health endpoint structure and authoritative ROI count."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "ATMOS Research API"
    assert data["phase"] == "Phase 14G"
    assert data["eval_artifacts_ready"] is True
    assert data["authoritative_roi_count"] == 15
    assert "device" in data


def test_research_summary_endpoint():
    """Verify research summary endpoint against actual corrected Phase 14G metrics."""
    response = client.get("/api/research/summary")
    assert response.status_code == 200
    data = response.json()

    assert data["split"] == "test"
    assert data["evaluated_roi_count"] == 15
    assert data["failed_roi_count"] == 0

    # Macro aggregates
    macro = data["macro_aggregates"]
    assert "e1_masked_l1" in macro
    assert "e2_masked_l1" in macro
    assert "delta_masked_l1" in macro
    assert macro["e1_masked_l1"]["count"] == 15

    # Check that delta values reflect actual experimental results
    # e.g., delta_masked_l1 mean is negative (improvement)
    assert macro["delta_masked_l1"]["mean"] < 0

    # Check paired statistical tests
    stats = data["paired_statistical_tests"]
    assert "masked_l1" in stats
    assert "masked_mse" in stats
    assert "masked_psnr" in stats
    assert "masked_ssim" in stats

    # SSIM improvement was statistically significant with exact Student's t and Wilcoxon
    assert stats["masked_ssim"]["paired_t_p_value"] == 0.002101
    assert stats["masked_ssim"]["wilcoxon_p_value"] == 0.001526
    assert stats["masked_l1"]["paired_t_p_value"] == 0.2229
    assert stats["masked_mse"]["paired_t_p_value"] == 0.1840
    assert stats["masked_psnr"]["paired_t_p_value"] == 0.1034

    # Checkpoints
    assert data["checkpoint_e1"]["model_type"] == "E1"
    assert data["checkpoint_e2"]["model_type"] == "E2"
    assert data["checkpoint_e1"]["epoch"] == 52
    assert data["checkpoint_e2"]["epoch"] == 73


def test_list_rois_endpoint():
    """Verify listing all 15 authoritative ROIs."""
    response = client.get("/api/research/rois")
    assert response.status_code == 200
    data = response.json()

    assert len(data) == 15
    roi_ids = [item["roi_id"] for item in data]

    # Verify every authoritative ROI is present
    for expected_roi in AUTHORITATIVE_TEST_ROIS:
        assert expected_roi in roi_ids

    # Verify cloud coverage is not all zero (coverage bug regression check)
    coverages = [item["input_cloud_coverage"] for item in data]
    assert max(coverages) > 0.0, "Input cloud coverages must not be all zero"
    assert sum(c == 0.0 for c in coverages) == 5  # Exactly 5 clear ROIs in 15 test set


def test_dataset_overview_endpoint():
    response = client.get("/api/research/dataset")
    assert response.status_code == 200
    data = response.json()
    assert data["total_roi_count"] == 82
    assert {split["split"]: split["roi_count"] for split in data["splits"]} == {
        "train": 50,
        "primary_validation": 10,
        "secondary_validation": 7,
        "held_out_test": 15,
    }
    test_rois = [roi for roi in data["rois"] if roi["split"] == "held_out_test"]
    assert len(test_rois) == 15
    assert all(roi["input_cloud_coverage"] is not None for roi in test_rois)
    assert all(roi["input_cloud_coverage"] is None for roi in data["rois"] if roi["split"] != "held_out_test")


def test_valid_roi_detail():
    """Verify single ROI retrieval for an authoritative test ROI."""
    target_roi = "roi206315"
    response = client.get(f"/api/research/roi/{target_roi}")
    assert response.status_code == 200
    data = response.json()

    assert data["roi_id"] == target_roi
    assert "input_cloud_coverage" in data
    assert "e1_masked_l1" in data
    assert "e2_masked_l1" in data
    assert "delta_masked_l1" in data
    assert "delta_masked_psnr" in data
    assert "delta_masked_ssim" in data
    assert data["visualization_url"] == f"/api/visualizations/{target_roi}_comparison.png"


def test_invalid_roi_rejection():
    """Verify that unapproved or unknown ROI strings return 404."""
    invalid_ids = [
        "roi999999",
        "roi_not_in_manifest",
        "train_roi101",
        "nonexistent_roi",
    ]
    for bad_id in invalid_ids:
        response = client.get(f"/api/research/roi/{bad_id}")
        assert response.status_code == 404, f"Expected 404 for invalid ID '{bad_id}'"
        assert "not in the authoritative Phase 14G" in response.json()["detail"]


def test_static_visualization_serving():
    """Verify static file serving for ROI comparison visualization."""
    target_roi = "roi206315"
    response = client.get(f"/api/visualizations/{target_roi}_comparison.png")
    assert response.status_code == 200
    assert response.headers["content-type"] in ["image/png", "application/octet-stream"]
    assert len(response.content) > 10000


def test_missing_artifacts_handling(monkeypatch):
    """Verify 503 response if evaluation artifacts are missing."""
    service = EvaluationDataService()
    monkeypatch.setattr(service, "check_artifacts_ready", lambda: False)
    monkeypatch.setattr(
        service,
        "load_summary",
        lambda: (_ for _ in ()).throw(FileNotFoundError("Simulated missing file")),
    )

    from phase3_atmos_application.backend import routes
    monkeypatch.setattr(routes, "data_service", service)

    response = client.get("/api/research/summary")
    assert response.status_code == 503
    assert "Evaluation artifacts not accessible" in response.json()["detail"]


def test_get_roi_panels_endpoint():
    """Verify metadata endpoint for 5-panel interactive viewer."""
    target_roi = "roi206315"
    response = client.get(f"/api/research/roi/{target_roi}/panels")
    assert response.status_code == 200
    data = response.json()
    assert data["roi_id"] == target_roi
    assert data["dimensions"]["width"] == 256
    assert data["dimensions"]["height"] == 256
    assert "cloudy_rgb" in data["panels"]
    assert "sar_composite" in data["panels"]
    assert "target_rgb" in data["panels"]
    assert "e1_rgb" in data["panels"]
    assert "e2_rgb" in data["panels"]
    assert "e1_error" in data["panels"]
    assert "e2_error" in data["panels"]
    assert len(data["available_bands"]["s2"]) == 13
    assert len(data["available_bands"]["sar"]) == 2


def test_get_panel_image_serving():
    """Verify individual panel image endpoint returns valid PNG streams."""
    target_roi = "roi206315"
    for p_type in ["cloudy_rgb", "e2_rgb", "sar_composite", "e1_error"]:
        response = client.get(f"/api/research/roi/{target_roi}/image/{p_type}")
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/png"
        assert len(response.content) > 500


@pytest.mark.parametrize("roi_id", AUTHORITATIVE_TEST_ROIS)
def test_authoritative_roi_panel_selection(roi_id):
    """Verify every test ROI resolves to its own five-panel imagery."""
    detail = client.get(f"/api/research/roi/{roi_id}")
    assert detail.status_code == 200
    assert detail.json()["roi_id"] == roi_id

    panels = client.get(f"/api/research/roi/{roi_id}/panels")
    assert panels.status_code == 200
    payload = panels.json()
    assert payload["roi_id"] == roi_id
    assert {
        "cloudy_rgb",
        "sar_composite",
        "target_rgb",
        "e1_rgb",
        "e2_rgb",
    }.issubset(payload["panels"])

    image = client.get(f"/api/research/roi/{roi_id}/image/e2_rgb")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"


def test_get_band_image_serving():
    """Verify spectral band image serving."""
    target_roi = "roi206315"
    # S2 band
    res1 = client.get(f"/api/research/roi/{target_roi}/band/cloudy/B04")
    assert res1.status_code == 200
    assert res1.headers["content-type"] == "image/png"
    assert len(res1.content) > 500

    # SAR band
    res2 = client.get(f"/api/research/roi/{target_roi}/band/sar/VV")
    assert res2.status_code == 200
    assert res2.headers["content-type"] == "image/png"
    assert len(res2.content) > 500


def test_panel_rejection_rules():
    """Verify 400 Bad Request on invalid image type or band."""
    target_roi = "roi206315"
    # Invalid image type
    res1 = client.get(f"/api/research/roi/{target_roi}/image/nonexistent_panel")
    assert res1.status_code == 400
    assert "Invalid image type" in res1.json()["detail"]

    # Invalid S2 band
    res2 = client.get(f"/api/research/roi/{target_roi}/band/cloudy/B99")
    assert res2.status_code == 400
    assert "Invalid Sentinel-2 band" in res2.json()["detail"]

    # Invalid SAR band
    res3 = client.get(f"/api/research/roi/{target_roi}/band/sar/XYZ")
    assert res3.status_code == 400
    assert "Invalid SAR band" in res3.json()["detail"]

    res3b = client.get(f"/api/research/roi/{target_roi}/band/other/B04")
    assert res3b.status_code == 400
    assert "Invalid band source" in res3b.json()["detail"]

    # Invalid ROI on panels
    res4 = client.get("/api/research/roi/unknown_roi_999/panels")
    assert res4.status_code == 404

    res5 = client.get("/api/research/roi/unknown_roi_999/image/e2_rgb")
    assert res5.status_code == 404

    res6 = client.get("/api/research/roi/unknown_roi_999/band/cloudy/B04")
    assert res6.status_code == 404


def test_missing_panel_resources_return_service_unavailable(monkeypatch):
    """Report unavailable raster/checkpoint inputs as a service failure, not a server error."""
    from phase3_atmos_application.backend import routes

    def missing_image(*_args):
        raise FileNotFoundError("test raster unavailable")

    monkeypatch.setattr(routes.panel_service, "get_panel_image_path", missing_image)
    response = client.get("/api/research/roi/roi206315/image/e2_rgb")
    assert response.status_code == 503
    assert "Image resources are unavailable" in response.json()["detail"]
