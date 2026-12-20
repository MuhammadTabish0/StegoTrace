"""Image quality, imperceptibility, and forensic visualization metrics."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from stegotrace.crypto_payload import bytes_to_bits
from stegotrace.dwt_dct import haar_dwt2, rgb_to_luminance


def compute_psnr(original: Image.Image, modified: Image.Image) -> float:
    """Compute Peak Signal-to-Noise Ratio (dB) between two RGB images."""
    a = np.asarray(original.convert("RGB"), dtype=np.float64)
    b = np.asarray(
        modified.convert("RGB").resize(original.size, Image.Resampling.BICUBIC),
        dtype=np.float64,
    )
    mse = float(np.mean((a - b) ** 2))
    if mse <= 1e-12:
        return float("inf")
    return 10.0 * math.log10((255.0 ** 2) / mse)


def compute_ssim(original: Image.Image, modified: Image.Image) -> float:
    """Compute Wang et al. (2004) Structural Similarity Index (SSIM) on luminance."""
    y1 = rgb_to_luminance(np.asarray(original.convert("RGB"), dtype=np.float32)).astype(
        np.float64
    )
    mod_aligned = modified.convert("RGB").resize(
        original.size, Image.Resampling.BICUBIC
    )
    y2 = rgb_to_luminance(np.asarray(mod_aligned, dtype=np.float32)).astype(np.float64)

    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    sigma = 1.5

    mu1 = gaussian_filter(y1, sigma=sigma)
    mu2 = gaussian_filter(y2, sigma=sigma)
    mu1_sq = mu1 * mu1
    mu2_sq = mu2 * mu2
    mu1_mu2 = mu1 * mu2

    sigma1_sq = np.maximum(0.0, gaussian_filter(y1 * y1, sigma=sigma) - mu1_sq)
    sigma2_sq = np.maximum(0.0, gaussian_filter(y2 * y2, sigma=sigma) - mu2_sq)
    sigma12 = gaussian_filter(y1 * y2, sigma=sigma) - mu1_mu2

    num = (2.0 * mu1_mu2 + c1) * (2.0 * sigma12 + c2)
    den = (mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2)
    return float(np.mean(num / den))


def compute_ber(expected_codeword: bytes, extracted_codeword: bytes) -> float:
    """Compute exact Bit Error Rate (BER) in [0.0, 1.0] between two equal-length codewords."""
    b1 = bytes_to_bits(expected_codeword)
    b2 = bytes_to_bits(extracted_codeword)
    if len(b1) != len(b2):
        raise ValueError("Codeword lengths must match")
    errors = sum(1 for x, y in zip(b1, b2) if x != y)
    return errors / len(b1)


def make_residual_heatmap(
    original: Image.Image, watermarked: Image.Image, amplification: float = 25.0
) -> Image.Image:
    """Generate an amplified false-color heatmap of |original - watermarked|."""
    a = np.asarray(original.convert("RGB"), dtype=np.float32)
    b = np.asarray(
        watermarked.convert("RGB").resize(original.size, Image.Resampling.BICUBIC),
        dtype=np.float32,
    )
    diff = np.mean(np.abs(a - b), axis=2)  # H x W
    norm = np.clip((diff * amplification) / 255.0, 0.0, 1.0)

    # Dark-navy -> cyan -> amber -> bright white forensic colormap
    r = np.clip(norm * 2.4 - 0.5, 0.0, 1.0)
    g = np.clip(np.sin(norm * math.pi * 0.92), 0.0, 1.0)
    b_ch = np.clip(0.15 + 0.85 * (1.0 - np.abs(norm - 0.35) * 2.2), 0.05, 1.0)
    rgb = np.stack([r, g, b_ch], axis=-1)
    rgb = np.where(norm[..., None] < 0.02, np.array([0.05, 0.07, 0.14]), rgb)
    return Image.fromarray(np.clip(rgb * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def make_dwt_subband_grid(image: Image.Image, max_dim: int = 512) -> Image.Image:
    """Build a visual 2x2 mosaic of 1-level 2D Haar DWT subbands (LL, LH, HL, HH)."""
    rgb = image.convert("RGB")
    w, h = rgb.size
    scale = min(1.0, max_dim / max(w, h))
    nw = max(32, int(w * scale) // 2 * 2)
    nh = max(32, int(h * scale) // 2 * 2)
    y = rgb_to_luminance(np.asarray(rgb.resize((nw, nh), Image.Resampling.BICUBIC)))
    ll, lh, hl, hh = haar_dwt2(y)

    def _norm_ll(arr: np.ndarray) -> np.ndarray:
        lo, hi = float(np.min(arr)), float(np.max(arr))
        if hi - lo < 1e-6:
            return np.zeros_like(arr, dtype=np.uint8)
        return np.clip((arr - lo) / (hi - lo) * 255.0, 0, 255).astype(np.uint8)

    def _norm_detail(arr: np.ndarray) -> np.ndarray:
        # Center at 128 and amplify edges so LH/HL/HH wavelets are clearly visible
        scale_val = max(float(np.percentile(np.abs(arr), 98)), 1.0)
        return np.clip(128.0 + (arr / scale_val) * 120.0, 0, 255).astype(np.uint8)

    top = np.concatenate([_norm_ll(ll), _norm_detail(hl)], axis=1)
    bot = np.concatenate([_norm_detail(lh), _norm_detail(hh)], axis=1)
    grid = np.concatenate([top, bot], axis=0)

    # Convert to RGB and draw crisp cyan dividing lines between subbands
    grid_rgb = np.stack([grid, grid, grid], axis=-1)
    mid_y, mid_x = ll.shape
    grid_rgb[mid_y - 1 : mid_y + 1, :, :] = [56, 189, 248]
    grid_rgb[:, mid_x - 1 : mid_x + 1, :] = [56, 189, 248]
    return Image.fromarray(grid_rgb, mode="RGB")


def compute_luminance_histograms(
    original: Image.Image, watermarked: Image.Image
) -> tuple[np.ndarray, np.ndarray]:
    """Return 256-bin normalized luminance histograms for original and watermarked."""
    y1 = rgb_to_luminance(np.asarray(original.convert("RGB"), dtype=np.float32))
    y2 = rgb_to_luminance(np.asarray(watermarked.convert("RGB"), dtype=np.float32))
    h1, _ = np.histogram(y1, bins=256, range=(0, 256), density=True)
    h2, _ = np.histogram(y2, bins=256, range=(0, 256), density=True)
    return h1, h2
