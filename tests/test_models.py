"""Tests for Phase 1 Neural Network Architectures: E1 and E2 U-Nets."""

import pytest
import torch

from phase1_research.models import (
    OpticalOnlyUNet,
    MultimodalFusionUNet,
    ConvBlock,
    UNetBackbone,
    count_parameters,
)


def test_parameter_counts():
    """Verify authoritative parameter counts for E1 and E2 models."""
    e1 = OpticalOnlyUNet(in_channels=13, out_channels=13)
    e2 = MultimodalFusionUNet(sar_channels=2, optical_channels=13, out_channels=13)

    e1_params = count_parameters(e1)
    e2_params = count_parameters(e2)

    assert e1_params == 1_960_845, f"E1 parameters expected 1960845, got {e1_params}"
    assert e2_params == 1_968_541, f"E2 parameters expected 1968541, got {e2_params}"

    # Difference is exactly the SAR 2-channel input projection conv layer
    diff = e2_params - e1_params
    assert diff == 7_696, f"Expected difference of 7696 params between E2 and E1, got {diff}"


def test_e1_forward_backward():
    """Verify E1 forward execution shape and gradient backpropagation."""
    model = OpticalOnlyUNet(in_channels=13, out_channels=13)
    x = torch.randn(2, 13, 256, 256, requires_grad=True)

    out = model(x)
    assert out.shape == (2, 13, 256, 256)
    assert torch.isfinite(out).all()

    loss = out.sum()
    loss.backward()

    assert x.grad is not None
    assert torch.isfinite(x.grad).all()

    for name, param in model.named_parameters():
        assert param.grad is not None, f"Parameter {name} has no gradient"
        assert torch.isfinite(param.grad).all(), f"Parameter {name} has non-finite gradient"


def test_e2_forward_backward():
    """Verify E2 forward execution shape and gradient backpropagation."""
    model = MultimodalFusionUNet(sar_channels=2, optical_channels=13, out_channels=13)
    opt = torch.randn(2, 13, 256, 256, requires_grad=True)
    sar = torch.randn(2, 2, 256, 256, requires_grad=True)

    out = model(opt, sar)
    assert out.shape == (2, 13, 256, 256)
    assert torch.isfinite(out).all()

    loss = out.sum()
    loss.backward()

    assert opt.grad is not None
    assert torch.isfinite(opt.grad).all()
    assert sar.grad is not None
    assert torch.isfinite(sar.grad).all()

    for name, param in model.named_parameters():
        assert param.grad is not None, f"Parameter {name} has no gradient"
        assert torch.isfinite(param.grad).all(), f"Parameter {name} has non-finite gradient"


def test_backbone_parity():
    """Verify that E1 and E2 share the exact identical UNetBackbone class and dimensions."""
    e1 = OpticalOnlyUNet()
    e2 = MultimodalFusionUNet()

    assert isinstance(e1.backbone, UNetBackbone)
    assert isinstance(e2.backbone, UNetBackbone)

    backbone_params_e1 = count_parameters(e1.backbone)
    backbone_params_e2 = count_parameters(e2.backbone)
    assert backbone_params_e1 == backbone_params_e2
