"""Image transformation & leak-channel attack simulator for robustness evaluation."""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Callable

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


@dataclass(frozen=True)
class AttackSpec:
    name: str
    category: str
    description: str
    apply_fn: Callable[[Image.Image], Image.Image]


def attack_none(image: Image.Image) -> Image.Image:
    """Lossless PNG round-trip (control baseline)."""
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def attack_jpeg(image: Image.Image, quality: int = 75) -> Image.Image:
    """Simulate JPEG compression with standard 4:2:0 chroma subsampling."""
    buf = io.BytesIO()
    image.convert("RGB").save(buf, format="JPEG", quality=int(quality), subsampling=2)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def attack_resize(image: Image.Image, scale: float = 0.75) -> Image.Image:
    """Simulate messaging-app downscaling or HiDPI screenshot upscaling."""
    w, h = image.size
    nw = max(64, int(round(w * scale)))
    nh = max(64, int(round(h * scale)))
    return image.convert("RGB").resize((nw, nh), resample=Image.Resampling.BICUBIC)


def attack_gaussian_noise(
    image: Image.Image, sigma: float = 6.0, seed: int = 1337
) -> Image.Image:
    """Add zero-mean additive Gaussian noise (sigma in pixel levels [0..255])."""
    arr = np.asarray(image.convert("RGB"), dtype=np.float32)
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, sigma, size=arr.shape).astype(np.float32)
    noisy = np.clip(arr + noise, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(noisy, mode="RGB")


def attack_gaussian_blur(image: Image.Image, radius: float = 1.0) -> Image.Image:
    """Apply Gaussian low-pass blur."""
    return image.convert("RGB").filter(ImageFilter.GaussianBlur(radius=radius))


def attack_brightness_contrast(
    image: Image.Image, brightness: float = 1.12, contrast: float = 1.15
) -> Image.Image:
    """Apply monitor/color-profile brightness & contrast shift."""
    img = ImageEnhance.Brightness(image.convert("RGB")).enhance(brightness)
    return ImageEnhance.Contrast(img).enhance(contrast)


def attack_social_media(image: Image.Image) -> Image.Image:
    """Simulate WhatsApp/Slack/Twitter sharing: 75% downscale + JPEG Q70 + slight tone shift."""
    step1 = attack_resize(image, scale=0.75)
    step2 = attack_brightness_contrast(step1, brightness=1.03, contrast=1.05)
    return attack_jpeg(step2, quality=70)


def attack_screenshot_sim(image: Image.Image) -> Image.Image:
    """Simulate full-frame OS screenshot re-encoded at JPEG Q80 with 85% display scaling."""
    step1 = attack_resize(image, scale=0.85)
    return attack_jpeg(step1, quality=80)


def attack_border_crop(image: Image.Image, border_pct: float = 0.03) -> Image.Image:
    """Crop a small percentage from all 4 borders (tests geometric crop boundary)."""
    w, h = image.size
    dx = int(round(w * border_pct))
    dy = int(round(h * border_pct))
    return image.convert("RGB").crop((dx, dy, w - dx, h - dy))


def default_benchmark_suite() -> list[AttackSpec]:
    """Ordered suite of attacks covering lossless, JPEG, scaling, noise, blur, and combined pipelines."""
    return [
        AttackSpec("Lossless PNG", "Control", "No degradation (PNG save/load)", attack_none),
        AttackSpec("JPEG Q90", "Compression", "High-quality JPEG re-save", lambda i: attack_jpeg(i, 90)),
        AttackSpec("JPEG Q75", "Compression", "Standard web / email JPEG", lambda i: attack_jpeg(i, 75)),
        AttackSpec("JPEG Q60", "Compression", "Aggressive JPEG compression", lambda i: attack_jpeg(i, 60)),
        AttackSpec("JPEG Q50", "Compression", "Heavy JPEG compression", lambda i: attack_jpeg(i, 50)),
        AttackSpec("Resize 75%", "Scaling", "Downscale to 75% resolution", lambda i: attack_resize(i, 0.75)),
        AttackSpec("Resize 50%", "Scaling", "Downscale to 50% resolution", lambda i: attack_resize(i, 0.50)),
        AttackSpec("Upscale 125%", "Scaling", "HiDPI 125% screenshot scale", lambda i: attack_resize(i, 1.25)),
        AttackSpec("Gaussian Noise (σ=6)", "Noise", "Sensor/re-encoding noise σ=6", lambda i: attack_gaussian_noise(i, 6.0)),
        AttackSpec("Gaussian Noise (σ=10)", "Noise", "Heavy noise σ=10", lambda i: attack_gaussian_noise(i, 10.0)),
        AttackSpec("Gaussian Blur (r=1.0)", "Filter", "Low-pass smoothing radius 1.0", lambda i: attack_gaussian_blur(i, 1.0)),
        AttackSpec("Brightness +12% / Contrast +15%", "Tone", "Display/gamma tone shift", lambda i: attack_brightness_contrast(i, 1.12, 1.15)),
        AttackSpec("Screenshot (85% + JPEG Q80)", "Combined", "Full-frame display capture", attack_screenshot_sim),
        AttackSpec("Social Media (75% + Tone + Q70)", "Combined", "WhatsApp / Slack re-encoding", attack_social_media),
    ]
