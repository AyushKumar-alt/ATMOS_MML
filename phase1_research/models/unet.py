
"""
ATMOS: Neural network architectures for cloud removal from Sentinel-2 imagery.

Two models are implemented:

1. OpticalOnlyUNet (E1)
   Input:  13 cloudy Sentinel-2 optical bands
   Output: 13 reconstructed Sentinel-2 optical bands

2. MultimodalFusionUNet (E2)
   Input:  13 cloudy Sentinel-2 bands + 2 Sentinel-1 SAR bands
   Output: 13 reconstructed Sentinel-2 optical bands

Both models use the same U-Net encoder-decoder backbone.

Important architectural detail:
E2 performs feature-level fusion. Optical and SAR inputs are first
projected independently into 16-channel feature representations.
These representations are concatenated and processed by a fusion
convolution before entering the shared U-Net backbone.

Implementation:
- PyTorch only.
- Group Normalization for small-batch stability.
- ReLU activation.
- Bilinear upsampling in the decoder.
- Skip connections between encoder and decoder stages.
"""

import torch
import torch.nn as nn


# ============================================================
# 1. BASIC CONVOLUTION BLOCK
# ============================================================

class ConvBlock(nn.Module):
    """
    Two consecutive convolution layers.

    Each convolution is followed by:
        1. Group Normalization
        2. ReLU activation

    This block is reused throughout the U-Net encoder,
    bottleneck and decoder.

    Args:
        in_channels: Number of input feature channels.
        out_channels: Number of output feature channels.
        num_groups: Number of groups used by GroupNorm.
    """

    def __init__(self, in_channels, out_channels, num_groups=4):
        super().__init__()

        # GroupNorm requires the number of channels to be
        # divisible by the number of groups.
        # Fall back to one group if divisibility is not satisfied.
        groups = num_groups if out_channels % num_groups == 0 else 1

        # First convolution:
        # Extracts local spatial features using a 3x3 kernel.
        # Padding=1 preserves height and width.
        # Bias is disabled because normalization follows it.
        self.conv1 = nn.Conv2d(
            in_channels,
            out_channels,
            kernel_size=3,
            padding=1,
            bias=False
        )

        # Normalizes feature activations channel-wise in groups.
        self.gn1 = nn.GroupNorm(groups, out_channels)

        # Introduces non-linearity.
        self.act1 = nn.ReLU(inplace=True)

        # Second convolution:
        # Further processes the features extracted by conv1.
        self.conv2 = nn.Conv2d(
            out_channels,
            out_channels,
            kernel_size=3,
            padding=1,
            bias=False
        )

        self.gn2 = nn.GroupNorm(groups, out_channels)
        self.act2 = nn.ReLU(inplace=True)

    def forward(self, x):
        """
        Forward pass through two convolution-normalization-
        activation sequences.
        """

        x = self.conv1(x)
        x = self.gn1(x)
        x = self.act1(x)

        x = self.conv2(x)
        x = self.gn2(x)
        x = self.act2(x)

        return x


# ============================================================
# 2. SHARED U-NET ENCODER-DECODER BACKBONE
# ============================================================

class UNetBackbone(nn.Module):
    """
    U-Net architecture shared by E1 and E2.

    Encoder:
        32 -> 64 -> 128

    Bottleneck:
        128 -> 256

    Decoder:
        256 -> 128 -> 64 -> 32

    The decoder uses bilinear upsampling and skip connections
    to recover spatial information from encoder feature maps.

    Args:
        in_features: Number of input feature channels.
        out_channels: Number of reconstructed output channels.
                      Default is 13 Sentinel-2 bands.
    """

    def __init__(self, in_features=32, out_channels=13):
        super().__init__()

        # ---------------- ENCODER ----------------

        # Level 1: Full spatial resolution.
        self.enc1 = ConvBlock(in_features, 32)
        self.pool1 = nn.MaxPool2d(kernel_size=2)

        # Level 2: Half spatial resolution.
        self.enc2 = ConvBlock(32, 64)
        self.pool2 = nn.MaxPool2d(kernel_size=2)

        # Level 3: One-quarter spatial resolution.
        self.enc3 = ConvBlock(64, 128)
        self.pool3 = nn.MaxPool2d(kernel_size=2)

        # ---------------- BOTTLENECK ----------------

        # Deepest feature representation.
        # Captures more abstract spatial context.
        self.bottleneck = ConvBlock(128, 256)

        # ---------------- DECODER ----------------

        # Upsample bottleneck features by a factor of two.
        self.up3 = nn.Upsample(
            scale_factor=2,
            mode="bilinear",
            align_corners=False
        )

        # Concatenate 256 decoder channels + 128 encoder channels.
        self.dec3 = ConvBlock(256 + 128, 128)

        self.up2 = nn.Upsample(
            scale_factor=2,
            mode="bilinear",
            align_corners=False
        )

        # Concatenate 128 decoder channels + 64 encoder channels.
        self.dec2 = ConvBlock(128 + 64, 64)

        self.up1 = nn.Upsample(
            scale_factor=2,
            mode="bilinear",
            align_corners=False
        )

        # Concatenate 64 decoder channels + 32 encoder channels.
        self.dec1 = ConvBlock(64 + 32, 32)

        # ---------------- OUTPUT LAYER ----------------

        # A 1x1 convolution maps the final 32 feature channels
        # to the 13 predicted Sentinel-2 optical bands.
        #
        # Spatial dimensions remain unchanged.
        self.final_conv = nn.Conv2d(
            32,
            out_channels,
            kernel_size=1
        )

    def forward(self, x):
        """
        Forward propagation through the U-Net.

        For a 256x256 input feature map:

        Encoder:
            e1: [B, 32, 256, 256]
            e2: [B, 64, 128, 128]
            e3: [B, 128, 64, 64]

        Bottleneck:
            b:  [B, 256, 32, 32]

        Decoder:
            d3: [B, 128, 64, 64]
            d2: [B, 64, 128, 128]
            d1: [B, 32, 256, 256]

        Output:
            [B, 13, 256, 256]
        """

        # -------- ENCODER --------

        # Extract full-resolution features.
        e1 = self.enc1(x)
        p1 = self.pool1(e1)

        # Extract features at half resolution.
        e2 = self.enc2(p1)
        p2 = self.pool2(e2)

        # Extract deeper features at quarter resolution.
        e3 = self.enc3(p2)
        p3 = self.pool3(e3)

        # -------- BOTTLENECK --------

        # Process the deepest feature representation.
        b = self.bottleneck(p3)

        # -------- DECODER --------

        # Upsample and combine with encoder level 3.
        u3 = self.up3(b)
        d3 = self.dec3(torch.cat([u3, e3], dim=1))

        # Upsample and combine with encoder level 2.
        u2 = self.up2(d3)
        d2 = self.dec2(torch.cat([u2, e2], dim=1))

        # Upsample and combine with encoder level 1.
        u1 = self.up1(d2)
        d1 = self.dec1(torch.cat([u1, e1], dim=1))

        # Generate the final 13-band optical reconstruction.
        out = self.final_conv(d1)

        return out


# ============================================================
# 3. E1: OPTICAL-ONLY U-NET
# ============================================================

class OpticalOnlyUNet(nn.Module):
    """
    E1: Optical-only reconstruction baseline.

    Input:
        Cloudy Sentinel-2:
        [B, 13, H, W]

    Output:
        Reconstructed clear Sentinel-2:
        [B, 13, H, W]

    The model first projects the 13 optical input channels
    into 32 feature channels.

    These features are then processed by the shared U-Net.
    """

    def __init__(self, in_channels=13, out_channels=13):
        super().__init__()

        # Convert 13 original optical channels into 32
        # learned feature channels.
        #
        # This projection preserves spatial dimensions.
        self.input_proj = nn.Sequential(

            nn.Conv2d(
                in_channels,
                32,
                kernel_size=3,
                padding=1,
                bias=False
            ),

            nn.GroupNorm(4, 32),

            nn.ReLU(inplace=True)
        )

        # The same U-Net backbone used by the multimodal model.
        self.backbone = UNetBackbone(
            in_features=32,
            out_channels=out_channels
        )

    def forward(self, cloudy, sar=None):
        """
        Forward pass for E1.

        The optional SAR argument is not used.
        It is retained for compatibility with a common
        model-calling interface.

        13 optical channels -> 32 features -> U-Net -> 13 outputs.
        """

        # Extract optical features.
        feat = self.input_proj(cloudy)

        # Reconstruct the 13 optical output bands.
        out = self.backbone(feat)

        return out


# ============================================================
# 4. E2: MULTIMODAL SAR-OPTICAL FUSION U-NET
# ============================================================

class MultimodalFusionUNet(nn.Module):
    """
    E2: Multimodal SAR-Optical reconstruction model.

    Inputs:
        Cloudy Sentinel-2:
            [B, 13, H, W]

        Sentinel-1 SAR:
            [B, 2, H, W]
            Channels represent VV and VH.

    Output:
        Reconstructed clear Sentinel-2:
            [B, 13, H, W]

    Fusion strategy:
        1. Project optical input into 16 feature channels.
        2. Project SAR input into 16 feature channels.
        3. Concatenate the two feature representations.
        4. Apply a convolutional fusion block.
        5. Process fused features using the shared U-Net.
    """

    def __init__(
        self,
        sar_channels=2,
        optical_channels=13,
        out_channels=13
    ):
        super().__init__()

        # ---------------- SAR FEATURE PROJECTION ----------------

        # Transform the two SAR channels (VV and VH)
        # into 16 learned feature channels.
        self.sar_proj = nn.Sequential(

            nn.Conv2d(
                sar_channels,
                16,
                kernel_size=3,
                padding=1,
                bias=False
            ),

            nn.GroupNorm(4, 16),

            nn.ReLU(inplace=True)
        )

        # ---------------- OPTICAL FEATURE PROJECTION ----------------

        # Independently transform the 13 Sentinel-2 channels
        # into 16 learned optical feature channels.
        self.opt_proj = nn.Sequential(

            nn.Conv2d(
                optical_channels,
                16,
                kernel_size=3,
                padding=1,
                bias=False
            ),

            nn.GroupNorm(4, 16),

            nn.ReLU(inplace=True)
        )

        # ---------------- FEATURE FUSION ----------------

        # Concatenation produces 32 channels:
        # 16 SAR features + 16 optical features.
        #
        # This convolution learns interactions between
        # the two modalities.
        self.fusion = nn.Sequential(

            nn.Conv2d(
                32,
                32,
                kernel_size=3,
                padding=1,
                bias=False
            ),

            nn.GroupNorm(4, 32),

            nn.ReLU(inplace=True)
        )

        # Same U-Net backbone used by E1.
        # This maintains architectural parity in the
        # main encoder-decoder reconstruction network.
        self.backbone = UNetBackbone(
            in_features=32,
            out_channels=out_channels
        )

    def forward(self, cloudy, sar):
        """
        Forward pass for E2.

        Optical input:
            [B, 13, H, W]

        SAR input:
            [B, 2, H, W]

        Fused representation:
            [B, 32, H, W]

        Reconstructed output:
            [B, 13, H, W]
        """

        # Extract radar features independently.
        sar_feat = self.sar_proj(sar)

        # Extract optical features independently.
        opt_feat = self.opt_proj(cloudy)

        # Concatenate both modalities along the channel dimension.
        fused_features = torch.cat(
            [sar_feat, opt_feat],
            dim=1
        )

        # Learn joint representations from both modalities.
        fused = self.fusion(fused_features)

        # Reconstruct the 13 optical output bands.
        out = self.backbone(fused)

        return out


# ============================================================
# 5. TRAINABLE PARAMETER COUNT
# ============================================================

def count_parameters(model: nn.Module) -> int:
    """
    Calculate the total number of trainable parameters.

    Only parameters with requires_grad=True are counted.
    """

    return sum(
        parameter.numel()
        for parameter in model.parameters()
        if parameter.requires_grad
    )


# ============================================================
# 6. OPTIONAL MODEL SUMMARY
# ============================================================

if __name__ == "__main__":

    # Instantiate both architectures.
    e1 = OpticalOnlyUNet()
    e2 = MultimodalFusionUNet()

    # Create example input tensors.
    # Batch size = 1, image size = 256x256.
    cloudy = torch.randn(1, 13, 256, 256)
    sar = torch.randn(1, 2, 256, 256)

    # Perform forward passes.
    with torch.no_grad():
        output_e1 = e1(cloudy)
        output_e2 = e2(cloudy, sar)

    # Display output dimensions.
    print("E1 output shape:", output_e1.shape)
    print("E2 output shape:", output_e2.shape)

    # Display trainable parameter counts.
    print("E1 parameters:", count_parameters(e1))
    print("E2 parameters:", count_parameters(e2))
