"""
model.py — 3D U-Net architecture for seismic fault detection.

Architecture follows FaultSeg3D design:
  - 4-level encoder with channels [16, 32, 64, 128]
  - Bottleneck with 256 channels
  - Symmetric decoder with trilinear upsampling + skip connections
  - BatchNorm3d after every Conv3d
  - ReLU activation except final Sigmoid layer
  - Input:  (batch, 1, 128, 128, 128)
  - Output: (batch, 1, 128, 128, 128) — sigmoid probability map
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import List


class ConvBlock3D(nn.Module):
    """Double 3D convolution block: Conv3d -> BN -> ReLU -> Conv3d -> BN -> ReLU.

    Args:
        in_channels (int): Number of input channels.
        out_channels (int): Number of output channels.
    """

    def __init__(self, in_channels: int, out_channels: int) -> None:
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv3d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm3d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv3d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm3d(out_channels),
            nn.ReLU(inplace=True),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass through double conv block.

        Args:
            x: shape (B, in_channels, D, H, W)

        Returns:
            shape (B, out_channels, D, H, W)
        """
        return self.block(x)


class EncoderBlock3D(nn.Module):
    """Encoder block: ConvBlock3D followed by stride-2 downsampling.

    Args:
        in_channels (int): Number of input channels.
        out_channels (int): Number of output channels.
    """

    def __init__(self, in_channels: int, out_channels: int) -> None:
        super().__init__()
        self.conv = ConvBlock3D(in_channels, out_channels)
        self.downsample = nn.Conv3d(
            out_channels, out_channels, kernel_size=3, stride=2, padding=1, bias=False
        )

    def forward(self, x: torch.Tensor) -> tuple:
        """Forward pass through encoder block.

        Args:
            x: shape (B, in_channels, D, H, W)

        Returns:
            Tuple[torch.Tensor, torch.Tensor]:
                skip: shape (B, out_channels, D, H, W) — for skip connection.
                down: shape (B, out_channels, D/2, H/2, W/2) — downsampled.
        """
        skip = self.conv(x)
        down = self.downsample(skip)
        return skip, down


class DecoderBlock3D(nn.Module):
    """Decoder block: trilinear upsample -> concat skip -> ConvBlock3D.

    Args:
        in_channels (int): Number of input channels (from deeper level).
        out_channels (int): Number of output channels.
    """

    def __init__(self, in_channels: int, out_channels: int) -> None:
        super().__init__()
        self.upsample = nn.Upsample(scale_factor=2, mode="trilinear", align_corners=False)
        # After concatenation with skip: in_channels + skip_channels
        self.conv = ConvBlock3D(in_channels + out_channels, out_channels)

    def forward(self, x: torch.Tensor, skip: torch.Tensor) -> torch.Tensor:
        """Forward pass through decoder block.

        Args:
            x: shape (B, in_channels, D, H, W) — from deeper level.
            skip: shape (B, out_channels, D*2, H*2, W*2) — from encoder.

        Returns:
            shape (B, out_channels, D*2, H*2, W*2)
        """
        x = self.upsample(x)
        # Handle size mismatch from rounding in upsampling
        diff_d = skip.shape[2] - x.shape[2]
        diff_h = skip.shape[3] - x.shape[3]
        diff_w = skip.shape[4] - x.shape[4]
        if diff_d > 0 or diff_h > 0 or diff_w > 0:
            x = F.pad(x, [0, diff_w, 0, diff_h, 0, diff_d])
        x = torch.cat([x, skip], dim=1)
        return self.conv(x)


class UNet3D(nn.Module):
    """3D U-Net for seismic fault detection.

    Architecture:
        Encoder: 4 levels, channels [16, 32, 64, 128], stride-2 conv downsampling
        Bottleneck: 256 channels
        Decoder: symmetric, trilinear upsampling + skip connections
        Final: Conv3d(16, 1, 1) -> Sigmoid

    Args:
        in_channels (int): Number of input channels (default: 1 for seismic).
        out_channels (int): Number of output channels (default: 1 for fault mask).
        encoder_channels (List[int]): Encoder channel counts per level.
        bottleneck_channels (int): Bottleneck channel count.
    """

    def __init__(
        self,
        in_channels: int = 1,
        out_channels: int = 1,
        encoder_channels: List[int] = None,
        bottleneck_channels: int = 256,
    ) -> None:
        super().__init__()

        if encoder_channels is None:
            encoder_channels = [16, 32, 64, 128]

        # Encoder path
        self.encoder1 = EncoderBlock3D(in_channels, encoder_channels[0])
        self.encoder2 = EncoderBlock3D(encoder_channels[0], encoder_channels[1])
        self.encoder3 = EncoderBlock3D(encoder_channels[1], encoder_channels[2])
        self.encoder4 = EncoderBlock3D(encoder_channels[2], encoder_channels[3])

        # Bottleneck
        self.bottleneck = ConvBlock3D(encoder_channels[3], bottleneck_channels)

        # Decoder path (symmetric)
        self.decoder4 = DecoderBlock3D(bottleneck_channels, encoder_channels[3])
        self.decoder3 = DecoderBlock3D(encoder_channels[3], encoder_channels[2])
        self.decoder2 = DecoderBlock3D(encoder_channels[2], encoder_channels[1])
        self.decoder1 = DecoderBlock3D(encoder_channels[1], encoder_channels[0])

        # Final 1x1x1 conv -> sigmoid
        self.final_conv = nn.Conv3d(encoder_channels[0], out_channels, kernel_size=1)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass through 3D U-Net.

        Args:
            x: shape (B, 1, 128, 128, 128) — single channel seismic amplitude.

        Returns:
            shape (B, 1, 128, 128, 128) — sigmoid probability map for faults.
        """
        # Shape assertion
        assert x.shape[2:] == (128, 128, 128), (
            f"Expected 128^3 patch, got {x.shape}"
        )

        # Encoder
        skip1, x = self.encoder1(x)   # skip1: (B,16,128,128,128), x: (B,16,64,64,64)
        skip2, x = self.encoder2(x)   # skip2: (B,32,64,64,64),   x: (B,32,32,32,32)
        skip3, x = self.encoder3(x)   # skip3: (B,64,32,32,32),   x: (B,64,16,16,16)
        skip4, x = self.encoder4(x)   # skip4: (B,128,16,16,16),  x: (B,128,8,8,8)

        # Bottleneck
        x = self.bottleneck(x)         # (B,256,8,8,8)

        # Decoder
        x = self.decoder4(x, skip4)    # (B,128,16,16,16)
        x = self.decoder3(x, skip3)    # (B,64,32,32,32)
        x = self.decoder2(x, skip2)    # (B,32,64,64,64)
        x = self.decoder1(x, skip1)    # (B,16,128,128,128)

        # Final output
        x = self.final_conv(x)         # (B,1,128,128,128)
        x = self.sigmoid(x)

        return x


# ---------------------------------------------------------------------------
# Test: run `python -m src.model` to verify forward pass
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=== Model Module Test ===")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    # Create model
    model = UNet3D(
        in_channels=1,
        out_channels=1,
        encoder_channels=[16, 32, 64, 128],
        bottleneck_channels=256,
    ).to(device)

    # Count parameters
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Total parameters:     {total_params:,}")
    print(f"Trainable parameters: {trainable_params:,}")

    # Test forward pass
    dummy_input = torch.randn(2, 1, 128, 128, 128).to(device)
    print(f"\nInput shape:  {dummy_input.shape}")

    with torch.no_grad():
        output = model(dummy_input)

    print(f"Output shape: {output.shape}")
    print(f"Output range: [{output.min().item():.4f}, {output.max().item():.4f}]")

    # Verify shapes
    assert output.shape == (2, 1, 128, 128, 128), (
        f"Expected output shape (2,1,128,128,128), got {output.shape}"
    )
    assert output.min() >= 0.0 and output.max() <= 1.0, (
        f"Sigmoid output should be in [0,1], got [{output.min():.4f}, {output.max():.4f}]"
    )

    # Test shape assertion
    try:
        bad_input = torch.randn(1, 1, 64, 64, 64).to(device)
        model(bad_input)
        assert False, "Should have raised AssertionError for wrong input size"
    except AssertionError as e:
        print(f"\nShape assertion caught correctly: {e}")

    print("\n=== ALL TESTS PASSED ===")
