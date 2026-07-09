# Copyright (c) MONAI Consortium
# Licensed under the Apache License, Version 2.0
#
# Sparse-Norm Lightweight SegMamba v2
# for multimodal 3D brain tumor segmentation.

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

from monai.networks.blocks.dynunet_block import UnetOutBlock

try:
    from mamba_ssm import Mamba

    MAMBA_AVAILABLE = True
except Exception:
    Mamba = None
    MAMBA_AVAILABLE = False


def _make_divisible(v: int, divisor: int = 8) -> int:
    """Round channel width to a hardware-friendly multiple."""
    return max(divisor, int((v + divisor / 2) // divisor * divisor))


def get_norm(num_channels: int) -> nn.Module:
    """GroupNorm used for 64^3 and lower-resolution feature maps."""
    if num_channels >= 32:
        groups = 8
    elif num_channels >= 16:
        groups = 4
    else:
        groups = 1

    while num_channels % groups != 0:
        groups -= 1

    return nn.GroupNorm(groups, num_channels)


class DropPath(nn.Module):
    """Per-sample stochastic depth."""

    def __init__(self, drop_prob: float = 0.0):
        super().__init__()
        self.drop_prob = float(drop_prob)

    def forward(self, x):
        if self.drop_prob == 0.0 or not self.training:
            return x

        keep_prob = 1.0 - self.drop_prob
        shape = (x.shape[0],) + (1,) * (x.ndim - 1)
        random_tensor = keep_prob + torch.rand(
            shape,
            dtype=x.dtype,
            device=x.device,
        )
        random_tensor.floor_()
        return x.div(keep_prob) * random_tensor


class ConvGNAct(nn.Module):
    """
    Conv3d + resolution-aware sparse normalization + activation.

    Sparse normalization policy:
    - output size 128^3 and kernel 3^3: BatchNorm3d;
    - output size 128^3 and kernel 1^3: no normalization;
    - all other output sizes: GroupNorm.
    """

    def __init__(
        self,
        in_ch: int,
        out_ch: int,
        kernel_size: int = 3,
        stride: int = 1,
        padding: int | None = None,
        groups: int = 1,
        act: bool = True,
    ):
        super().__init__()

        if padding is None:
            padding = kernel_size // 2

        self.in_ch = in_ch
        self.out_ch = out_ch
        self.kernel_size = kernel_size
        self.stride = stride
        self.groups = groups

        self.conv = nn.Conv3d(
            in_ch,
            out_ch,
            kernel_size=kernel_size,
            stride=stride,
            padding=padding,
            groups=groups,
            bias=False,
        )

        # Keep both modules to preserve the current model state_dict layout.
        self.norm = get_norm(out_ch)
        self.highres_norm = nn.BatchNorm3d(
            out_ch,
            eps=1e-5,
            momentum=0.1,
            affine=True,
            track_running_stats=True,
        )
        self.act = nn.GELU() if act else nn.Identity()

    def forward(self, x):
        y = self.conv(x)
        spatial_shape = tuple(y.shape[-3:])

        if spatial_shape == (128, 128, 128):
            if self.kernel_size == 3:
                y = self.highres_norm(y)
            # 1x1x1 high-resolution channel-mixing convolution: no norm.
        else:
            y = self.norm(y)

        return self.act(y)


class DepthwiseSeparableConv3d(nn.Module):
    """Depthwise 3x3x3 convolution followed by pointwise 1x1x1 convolution."""

    def __init__(self, channels: int):
        super().__init__()

        self.channels = channels

        self.dw = ConvGNAct(
            channels,
            channels,
            kernel_size=3,
            stride=1,
            padding=1,
            groups=channels,
            act=True,
        )
        self.pw = ConvGNAct(
            channels,
            channels,
            kernel_size=1,
            stride=1,
            padding=0,
            groups=1,
            act=True,
        )

    def forward(self, x):
        x = self.dw(x)
        x = self.pw(x)
        return x


class SEBlock3D(nn.Module):
    """Lightweight squeeze-and-excitation channel attention."""

    def __init__(self, channels: int, reduction: int = 8):
        super().__init__()

        hidden = max(channels // reduction, 4)

        self.pool = nn.AdaptiveAvgPool3d(1)
        self.fc = nn.Sequential(
            nn.Conv3d(channels, hidden, kernel_size=1, bias=True),
            nn.GELU(),
            nn.Conv3d(hidden, channels, kernel_size=1, bias=True),
            nn.Sigmoid(),
        )

    def forward(self, x):
        weight = self.fc(self.pool(x))
        return x * weight


class ModalityAwareStem(nn.Module):
    """Modality-specific shallow extraction, gating, and multimodal fusion."""

    def __init__(self, in_chans: int, out_chans: int):
        super().__init__()

        self.in_chans = in_chans

        self.modality_conv = nn.Sequential(
            nn.Conv3d(
                in_chans,
                in_chans,
                kernel_size=3,
                padding=1,
                groups=in_chans,
                bias=False,
            ),
            nn.InstanceNorm3d(in_chans),
            nn.GELU(),
        )

        hidden = max(in_chans * 2, 8)

        self.modality_gate = nn.Sequential(
            nn.AdaptiveAvgPool3d(1),
            nn.Conv3d(in_chans, hidden, kernel_size=1, bias=True),
            nn.GELU(),
            nn.Conv3d(hidden, in_chans, kernel_size=1, bias=True),
            nn.Sigmoid(),
        )

        self.fuse = nn.Sequential(
            ConvGNAct(
                in_chans,
                out_chans,
                kernel_size=3,
                stride=1,
                padding=1,
            ),
            DepthwiseSeparableConv3d(out_chans),
        )

    def forward(self, x):
        x = self.modality_conv(x)
        gate = self.modality_gate(x)
        x = x * gate
        return self.fuse(x)


class SafeMamba3D(nn.Module):
    """
    Mamba-based global modeling with axial-convolution fallback.

    Mamba is used only when the number of spatial tokens does not exceed
    token_threshold; otherwise the axial fallback is used.
    """

    def __init__(
        self,
        channels: int,
        d_state: int = 8,
        d_conv: int = 3,
        expand: int = 1,
        token_threshold: int = 8192,
        name: str = "",
    ):
        super().__init__()

        self.name = name
        self.channels = channels
        self.token_threshold = token_threshold
        self.use_mamba = MAMBA_AVAILABLE

        self.norm = nn.LayerNorm(channels)

        if self.use_mamba:
            try:
                self.mamba = Mamba(
                    d_model=channels,
                    d_state=d_state,
                    d_conv=d_conv,
                    expand=expand,
                    bimamba_type="v3",
                )
            except Exception:
                self.use_mamba = False
                self.mamba = None
        else:
            self.mamba = None

        self.axial_fallback = nn.Sequential(
            nn.Conv3d(
                channels,
                channels,
                kernel_size=(1, 1, 5),
                padding=(0, 0, 2),
                groups=channels,
                bias=False,
            ),
            nn.Conv3d(
                channels,
                channels,
                kernel_size=(1, 5, 1),
                padding=(0, 2, 0),
                groups=channels,
                bias=False,
            ),
            nn.Conv3d(
                channels,
                channels,
                kernel_size=(5, 1, 1),
                padding=(2, 0, 0),
                groups=channels,
                bias=False,
            ),
            get_norm(channels),
            nn.GELU(),
            nn.Conv3d(
                channels,
                channels,
                kernel_size=1,
                bias=False,
            ),
        )

    def forward(self, x):
        b, c, d, h, w = x.shape
        n_tokens = d * h * w

        if (
            self.use_mamba
            and self.mamba is not None
            and n_tokens <= self.token_threshold
        ):
            residual = x
            x_flat = x.flatten(2).transpose(1, 2).contiguous()
            x_flat = self.norm(x_flat)
            x_flat = self.mamba(x_flat)
            x = (
                x_flat.transpose(1, 2)
                .reshape(b, c, d, h, w)
                .contiguous()
            )
            return x + residual

        return x + self.axial_fallback(x)


class LiteMambaConvBlock(nn.Module):
    """Hybrid local-convolution and global-Mamba residual block."""

    def __init__(
        self,
        channels: int,
        drop_path: float = 0.0,
        mamba_token_threshold: int = 8192,
    ):
        super().__init__()

        self.channels = channels
        self.c1 = channels // 2
        self.c2 = channels - self.c1

        self.pre = ConvGNAct(
            channels,
            channels,
            kernel_size=1,
            padding=0,
        )

        self.local_branch = DepthwiseSeparableConv3d(self.c1)

        self.global_branch = SafeMamba3D(
            self.c2,
            d_state=8,
            d_conv=3,
            expand=1,
            token_threshold=mamba_token_threshold,
            name=f"C{channels}",
        )

        # Keep Sequential indexing to preserve the current state_dict layout.
        self.fuse = nn.Sequential(
            ConvGNAct(
                channels,
                channels,
                kernel_size=1,
                padding=0,
            ),
            SEBlock3D(
                channels,
                reduction=8,
            ),
        )

        self.drop_path = DropPath(drop_path)

    def forward(self, x):
        residual = x

        x = self.pre(x)
        x1, x2 = torch.split(
            x,
            [self.c1, self.c2],
            dim=1,
        )

        x1 = self.local_branch(x1)
        x2 = self.global_branch(x2)

        x = torch.cat([x1, x2], dim=1)
        x = self.fuse(x)
        x = self.drop_path(x)

        return residual + x


class EncoderStage(nn.Module):
    """Optional downsampling followed by LiteMambaConvBlock stack."""

    def __init__(
        self,
        in_ch: int,
        out_ch: int,
        depth: int,
        downsample: bool = True,
        drop_path: float = 0.0,
        mamba_token_threshold: int = 8192,
    ):
        super().__init__()

        if downsample:
            self.down = ConvGNAct(
                in_ch,
                out_ch,
                kernel_size=3,
                stride=2,
                padding=1,
            )
        elif in_ch != out_ch:
            self.down = ConvGNAct(
                in_ch,
                out_ch,
                kernel_size=1,
                stride=1,
                padding=0,
            )
        else:
            self.down = nn.Identity()

        self.blocks = nn.Sequential(
            *[
                LiteMambaConvBlock(
                    out_ch,
                    drop_path=drop_path,
                    mamba_token_threshold=mamba_token_threshold,
                )
                for _ in range(depth)
            ]
        )

    def forward(self, x):
        x = self.down(x)
        return self.blocks(x)


class SkipAttentionGate(nn.Module):
    """Attention gate for encoder skip features."""

    def __init__(
        self,
        skip_ch: int,
        gate_ch: int,
        inter_ch: int | None = None,
    ):
        super().__init__()

        if inter_ch is None:
            inter_ch = max(skip_ch // 2, 8)

        self.theta = nn.Conv3d(
            skip_ch,
            inter_ch,
            kernel_size=1,
            bias=False,
        )
        self.phi = nn.Conv3d(
            gate_ch,
            inter_ch,
            kernel_size=1,
            bias=False,
        )
        self.psi = nn.Sequential(
            nn.GELU(),
            nn.Conv3d(
                inter_ch,
                1,
                kernel_size=1,
                bias=True,
            ),
            nn.Sigmoid(),
        )

    def forward(self, skip, gate):
        if skip.shape[2:] != gate.shape[2:]:
            gate = F.interpolate(
                gate,
                size=skip.shape[2:],
                mode="trilinear",
                align_corners=False,
            )

        attn = self.psi(
            self.theta(skip) + self.phi(gate)
        )
        return skip * attn


class UpStage(nn.Module):
    """Upsampling, skip attention, feature reduction, and refinement."""

    def __init__(
        self,
        in_ch: int,
        skip_ch: int,
        out_ch: int,
        depth: int = 1,
        drop_path: float = 0.0,
        mamba_token_threshold: int = 4096,
    ):
        super().__init__()

        self.up = nn.ConvTranspose3d(
            in_ch,
            out_ch,
            kernel_size=2,
            stride=2,
            bias=False,
        )

        self.attn = SkipAttentionGate(
            skip_ch=skip_ch,
            gate_ch=out_ch,
            inter_ch=max(out_ch // 2, 8),
        )

        self.reduce = ConvGNAct(
            out_ch + skip_ch,
            out_ch,
            kernel_size=1,
            stride=1,
            padding=0,
        )

        self.blocks = nn.Sequential(
            *[
                LiteMambaConvBlock(
                    out_ch,
                    drop_path=drop_path,
                    mamba_token_threshold=mamba_token_threshold,
                )
                for _ in range(depth)
            ]
        )

    def forward(self, x, skip):
        x = self.up(x)

        if x.shape[2:] != skip.shape[2:]:
            x = F.interpolate(
                x,
                size=skip.shape[2:],
                mode="trilinear",
                align_corners=False,
            )

        skip = self.attn(skip, x)
        x = torch.cat([x, skip], dim=1)
        x = self.reduce(x)

        return self.blocks(x)


class SegMamba(nn.Module):
    """
    Sparse-Norm Lightweight SegMamba v2.

    Input:
        [B, in_chans, D, H, W]

    Output:
        [B, out_chans, D, H, W]
    """

    def __init__(
        self,
        in_chans: int = 4,
        out_chans: int = 4,
        depths: list[int] = [2, 2, 2, 2],
        feat_size: list[int] = [48, 96, 192, 384],
        drop_path_rate: float = 0.0,
        layer_scale_init_value: float = 1e-6,
        hidden_size: int = 768,
        norm_name: str = "instance",
        conv_block: bool = True,
        res_block: bool = True,
        spatial_dims: int = 3,
        width_scale: float = 0.75,
        mamba_token_threshold: int = 32768,
    ) -> None:
        super().__init__()

        assert spatial_dims == 3, (
            "This lightweight SegMamba implementation supports 3D inputs only."
        )

        self.in_chans = in_chans
        self.out_chans = out_chans
        self.depths = depths
        self.width_scale = width_scale
        self.mamba_token_threshold = mamba_token_threshold

        self.feat_size = [
            _make_divisible(
                max(8, int(c * width_scale)),
                8,
            )
            for c in feat_size
        ]

        c0, c1, c2, c3 = self.feat_size
        c4 = _make_divisible(c3 * 2, 8)

        total_blocks = sum(depths) + 4
        if total_blocks > 1:
            dp_rates = torch.linspace(
                0,
                drop_path_rate,
                total_blocks,
            ).tolist()
        else:
            dp_rates = [drop_path_rate]

        dp_idx = 0

        self.stem = ModalityAwareStem(
            in_chans,
            c0,
        )

        self.enc1 = EncoderStage(
            c0,
            c0,
            depth=max(1, depths[0]),
            downsample=False,
            drop_path=dp_rates[dp_idx],
            mamba_token_threshold=0,
        )
        dp_idx += depths[0]

        self.enc2 = EncoderStage(
            c0,
            c1,
            depth=max(1, depths[1]),
            downsample=True,
            drop_path=dp_rates[
                min(dp_idx, len(dp_rates) - 1)
            ],
            mamba_token_threshold=0,
        )
        dp_idx += depths[1]

        self.enc3 = EncoderStage(
            c1,
            c2,
            depth=max(1, depths[2]),
            downsample=True,
            drop_path=dp_rates[
                min(dp_idx, len(dp_rates) - 1)
            ],
            mamba_token_threshold=mamba_token_threshold,
        )
        dp_idx += depths[2]

        self.enc4 = EncoderStage(
            c2,
            c3,
            depth=max(1, depths[3]),
            downsample=True,
            drop_path=dp_rates[
                min(dp_idx, len(dp_rates) - 1)
            ],
            mamba_token_threshold=mamba_token_threshold,
        )

        self.bottleneck_down = ConvGNAct(
            c3,
            c4,
            kernel_size=3,
            stride=2,
            padding=1,
        )

        self.bottleneck = nn.Sequential(
            LiteMambaConvBlock(
                c4,
                drop_path=drop_path_rate,
                mamba_token_threshold=mamba_token_threshold,
            ),
            LiteMambaConvBlock(
                c4,
                drop_path=drop_path_rate,
                mamba_token_threshold=mamba_token_threshold,
            ),
        )

        self.dec4 = UpStage(
            in_ch=c4,
            skip_ch=c3,
            out_ch=c3,
            depth=1,
            drop_path=0.0,
            mamba_token_threshold=mamba_token_threshold,
        )

        self.dec3 = UpStage(
            in_ch=c3,
            skip_ch=c2,
            out_ch=c2,
            depth=1,
            drop_path=0.0,
            mamba_token_threshold=mamba_token_threshold,
        )

        self.dec2 = UpStage(
            in_ch=c2,
            skip_ch=c1,
            out_ch=c1,
            depth=1,
            drop_path=0.0,
            mamba_token_threshold=0,
        )

        self.dec1 = UpStage(
            in_ch=c1,
            skip_ch=c0,
            out_ch=c0,
            depth=1,
            drop_path=0.0,
            mamba_token_threshold=0,
        )

        self.refine = nn.Sequential(
            DepthwiseSeparableConv3d(c0),
            SEBlock3D(c0, reduction=8),
        )

        self.out = UnetOutBlock(
            spatial_dims=3,
            in_channels=c0,
            out_channels=out_chans,
        )

        self._init_weights()

    def _init_weights(self):
        for module in self.modules():
            if isinstance(module, nn.Conv3d):
                nn.init.kaiming_normal_(
                    module.weight,
                    mode="fan_out",
                    nonlinearity="relu",
                )
                if module.bias is not None:
                    nn.init.zeros_(module.bias)

            elif isinstance(module, nn.ConvTranspose3d):
                nn.init.kaiming_normal_(
                    module.weight,
                    mode="fan_out",
                    nonlinearity="relu",
                )
                if module.bias is not None:
                    nn.init.zeros_(module.bias)

            elif isinstance(
                module,
                (
                    nn.GroupNorm,
                    nn.InstanceNorm3d,
                    nn.BatchNorm3d,
                ),
            ):
                if (
                    hasattr(module, "weight")
                    and module.weight is not None
                ):
                    nn.init.ones_(module.weight)

                if (
                    hasattr(module, "bias")
                    and module.bias is not None
                ):
                    nn.init.zeros_(module.bias)

            elif isinstance(module, nn.LayerNorm):
                nn.init.ones_(module.weight)
                nn.init.zeros_(module.bias)

    def forward(self, x):
        x0 = self.stem(x)
        e1 = self.enc1(x0)

        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        e4 = self.enc4(e3)

        b = self.bottleneck_down(e4)
        b = self.bottleneck(b)

        d4 = self.dec4(b, e4)
        d3 = self.dec3(d4, e3)
        d2 = self.dec2(d3, e2)
        d1 = self.dec1(d2, e1)

        d1 = self.refine(d1)
        return self.out(d1)


__all__ = ["SegMamba"]