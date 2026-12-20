"""Procedural generator for realistic confidential sample images (zero external asset deps)."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        ["arialbd.ttf", "DejaVuSans-Bold.ttf", "seguiemj.ttf"]
        if bold
        else ["arial.ttf", "DejaVuSans.ttf", "segoeui.ttf"]
    )
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def generate_confidential_slide(width: int = 1024, height: int = 640) -> Image.Image:
    """Create a realistic executive confidential briefing slide (mostly light background)."""
    # Subtle off-white gradient background (realistic slide deck)
    y_grad = np.linspace(248, 232, height, dtype=np.float32)[:, None]
    x_grad = np.linspace(0, 8, width, dtype=np.float32)[None, :]
    base_r = np.clip(y_grad - x_grad * 0.4, 0, 255)
    base_g = np.clip(y_grad - x_grad * 0.2, 0, 255)
    base_b = np.clip(y_grad + 4 - x_grad * 0.1, 0, 255)
    bg = np.stack([base_r, base_g, base_b], axis=-1).astype(np.uint8)
    img = Image.fromarray(bg, mode="RGB")
    draw = ImageDraw.Draw(img)

    # Top corporate banner
    draw.rectangle([0, 0, width, 96], fill=(15, 23, 42))
    draw.rectangle([0, 96, width, 102], fill=(14, 165, 233))

    f_title = _load_font(30, bold=True)
    f_sub = _load_font(17, bold=False)
    f_h2 = _load_font(22, bold=True)
    f_body = _load_font(16, bold=False)
    f_badge = _load_font(15, bold=True)

    draw.text((36, 22), "PROJECT HELIOS — Q4 ACQUISITION BRIEFING", fill=(248, 250, 252), font=f_title)
    draw.text((36, 62), "INTERNAL BOARD DISTRIBUTION ONLY  |  DO NOT FORWARD OUTSIDE EXECUTIVE TEAM", fill=(148, 163, 184), font=f_sub)

    # Red classification badge
    draw.rounded_rectangle([width - 210, 26, width - 32, 68], radius=8, fill=(185, 28, 28))
    draw.text((width - 190, 38), "CONFIDENTIAL", fill=(255, 255, 255), font=f_badge)

    # Left card: Key financial projections
    draw.rounded_rectangle([36, 130, 500, 560], radius=12, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    draw.text((58, 152), "Projected Valuation Summary", fill=(15, 23, 42), font=f_h2)
    metrics = [
        ("Target Offer Price", "$418.5M USD", (14, 116, 144)),
        ("Expected Synergies (Yr 1)", "$42.0M EBITDA", (22, 163, 74)),
        ("Signing Window", "Jan 18 - Jan 24, 2027", (30, 64, 175)),
        ("Integration Lead", "Strategic M&A Group", (71, 85, 105)),
        ("Regulatory Filing", "Pending HSR Phase II", (180, 83, 9)),
    ]
    y_pos = 205
    for label, value, color in metrics:
        draw.rounded_rectangle([58, y_pos, 476, y_pos + 54], radius=8, fill=(241, 245, 249))
        draw.text((74, y_pos + 8), label, fill=(71, 85, 105), font=f_body)
        draw.text((74, y_pos + 29), value, fill=color, font=f_badge)
        y_pos += 66

    # Right card: Revenue projection bar chart
    draw.rounded_rectangle([528, 130, width - 36, 560], radius=12, fill=(255, 255, 255), outline=(203, 213, 225), width=2)
    draw.text((552, 152), "Combined Revenue Forecast ($M)", fill=(15, 23, 42), font=f_h2)
    # Chart axes
    draw.line([(570, 495), (width - 66, 495)], fill=(100, 116, 139), width=2)
    draw.line([(570, 210), (570, 495)], fill=(100, 116, 139), width=2)
    bars = [("2025", 130, (100, 116, 139)), ("2026", 175, (59, 130, 246)), ("2027E", 230, (14, 165, 233)), ("2028E", 265, (16, 185, 129))]
    bx = 605
    for yr, h_val, col in bars:
        draw.rounded_rectangle([bx, 495 - h_val, bx + 64, 495], radius=6, fill=col)
        draw.text((bx + 12, 504), yr, fill=(51, 65, 85), font=f_body)
        draw.text((bx + 10, 472 - h_val), f"${h_val}M", fill=(15, 23, 42), font=f_badge)
        bx += 92

    # Footer
    draw.rectangle([0, height - 44, width, height], fill=(226, 232, 240))
    draw.text((36, height - 30), "StegoTrace Protected Asset  |  Unique Invisible Recipient Watermark Embedded", fill=(71, 85, 105), font=f_body)
    return img


def generate_technical_blueprint(width: int = 1024, height: int = 640) -> Image.Image:
    """Create a dark engineering schematic blueprint (tests dark/high-contrast technical diagrams)."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    # Deep blueprint radial vignette
    cx, cy = width * 0.5, height * 0.5
    dist = np.sqrt(((xx - cx) / width) ** 2 + ((yy - cy) / height) ** 2)
    r = np.clip(12 + 16 * (1.0 - dist), 6, 40)
    g = np.clip(36 + 34 * (1.0 - dist), 18, 90)
    b = np.clip(78 + 56 * (1.0 - dist), 40, 160)
    arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img)

    # Blueprint grid
    for gx in range(0, width, 32):
        col = (35, 78, 132) if gx % 128 == 0 else (22, 54, 98)
        draw.line([(gx, 0), (gx, height)], fill=col, width=1)
    for gy in range(0, height, 32):
        col = (35, 78, 132) if gy % 128 == 0 else (22, 54, 98)
        draw.line([(0, gy), (width, gy)], fill=col, width=1)

    # Outer engineering border
    draw.rectangle([20, 20, width - 20, height - 20], outline=(125, 211, 252), width=2)
    f_title = _load_font(26, bold=True)
    f_lbl = _load_font(15, bold=True)
    f_sm = _load_font(13, bold=False)

    draw.text((42, 36), "CRYPTO-ENCLAVE SoC REV 4.2 — HARDWARE ARCHITECTURE", fill=(224, 242, 254), font=f_title)
    draw.text((42, 70), "PROPRIETARY SCHEMATIC  |  CLASSIFICATION: RESTRICTED R&D", fill=(125, 211, 252), font=f_sm)

    # Functional blocks
    blocks = [
        (80, 140, 310, 260, "TRNG + PUF KEY VAULT", (56, 189, 248)),
        (390, 140, 650, 260, "AES-256 / SHA-3 ENGINE", (34, 211, 238)),
        (730, 140, 945, 260, "SECURE BOOT ROM", (129, 140, 248)),
        (80, 340, 380, 490, "ISOLATED SRAM (512 KB)", (52, 211, 153)),
        (460, 340, 945, 490, "DMA FIREWALL & BUS MONITOR", (251, 191, 36)),
    ]
    for x0, y0, x1, y1, title, accent in blocks:
        draw.rectangle([x0, y0, x1, y1], fill=(15, 42, 82), outline=accent, width=3)
        draw.rectangle([x0, y0, x1, y0 + 34], fill=(24, 62, 114), outline=accent, width=2)
        draw.text((x0 + 14, y0 + 9), title, fill=(240, 249, 255), font=f_lbl)
        # Pin ticks
        for px in range(x0 + 24, x1 - 16, 26):
            draw.line([(px, y1), (px, y1 + 10)], fill=accent, width=2)

    # Interconnect buses
    bus_col = (186, 230, 253)
    draw.line([(310, 200), (390, 200)], fill=bus_col, width=4)
    draw.line([(650, 200), (730, 200)], fill=bus_col, width=4)
    draw.line([(520, 260), (520, 340)], fill=bus_col, width=4)
    draw.line([(230, 260), (230, 340)], fill=bus_col, width=4)
    draw.line([(380, 415), (460, 415)], fill=bus_col, width=4)

    # Spec title block bottom-right
    draw.rectangle([620, 520, width - 36, height - 34], fill=(12, 34, 68), outline=(125, 211, 252), width=2)
    draw.text((636, 534), "DWG NO: ENCL-2026-094", fill=(224, 242, 254), font=f_lbl)
    draw.text((636, 560), "NODE: 3nm FinFET   |   SCALE: 1:1   |   REV: 4.2", fill=(148, 163, 184), font=f_sm)
    return img


def generate_prototype_photo(width: int = 1024, height: int = 640) -> Image.Image:
    """Create a rich continuous-tone synthetic hardware prototype studio photograph."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    xn = xx / width
    yn = yy / height

    # Studio cyclorama lighting gradient with warm key light and cool rim light
    key = np.exp(-((xn - 0.35) ** 2 / 0.22 + (yn - 0.32) ** 2 / 0.25))
    rim = np.exp(-((xn - 0.82) ** 2 / 0.18 + (yn - 0.25) ** 2 / 0.20))

    # Subtle realistic surface texture (deterministic low-amplitude studio grain)
    rng = np.random.default_rng(2026)
    texture = (
        6.0 * np.sin(xx * 0.035 + yy * 0.02)
        + 4.0 * np.cos(xx * 0.08 - yy * 0.05)
        + rng.normal(0.0, 2.5, size=(height, width))
    )

    r = np.clip(48 + 150 * key + 42 * rim + 35 * (1.0 - yn) + texture, 0, 255)
    g = np.clip(56 + 132 * key + 78 * rim + 30 * (1.0 - yn) + texture, 0, 255)
    b = np.clip(74 + 110 * key + 128 * rim + 42 * (1.0 - yn) + texture, 0, 255)

    # Studio table surface in lower third
    table_mask = yn > 0.68
    table_shade = (1.0 - (yn - 0.68) * 1.4) * 0.85
    r = np.where(table_mask, np.clip(62 * table_shade + 55 * key + texture * 0.6, 0, 255), r)
    g = np.where(table_mask, np.clip(66 * table_shade + 52 * key + texture * 0.6, 0, 255), g)
    b = np.where(table_mask, np.clip(76 * table_shade + 50 * key + texture * 0.6, 0, 255), b)

    # Metallic optical prototype sphere / lens dome in center
    cx, cy, rad = width * 0.48, height * 0.47, 155.0
    dx, dy = xx - cx, yy - cy
    r_dist = np.sqrt(dx * dx + dy * dy)
    inside = r_dist <= rad
    nz = np.sqrt(np.maximum(0.0, 1.0 - (r_dist / rad) ** 2))
    nx = dx / rad
    ny = dy / rad
    # Phong shading
    lx, ly, lz = -0.45, -0.55, 0.70
    diff = np.maximum(0.0, nx * lx + ny * ly + nz * lz)
    spec = np.power(np.maximum(0.0, (nx * lx + ny * ly + nz * lz + nz) / math.sqrt(2.0)), 18.0)

    sr = np.clip(28 + 165 * diff + 210 * spec, 0, 255)
    sg = np.clip(44 + 175 * diff + 225 * spec, 0, 255)
    sb = np.clip(68 + 195 * diff + 245 * spec, 0, 255)

    r = np.where(inside, sr, r)
    g = np.where(inside, sg, g)
    b = np.where(inside, sb, b)

    # Soft cast shadow on table
    sh = np.exp(-(((xx - (cx + 35)) / 185.0) ** 2 + ((yy - (cy + 150)) / 32.0) ** 2))
    shadow_factor = np.where(table_mask, 1.0 - 0.55 * sh, 1.0)
    rgb = np.stack([r * shadow_factor, g * shadow_factor, b * shadow_factor], axis=-1)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")

    # Subtle lab tag overlay in corner
    draw = ImageDraw.Draw(img)
    f_lbl = _load_font(16, bold=True)
    draw.rounded_rectangle([28, 26, 390, 64], radius=6, fill=(15, 23, 42))
    draw.text((42, 36), "LAB PROTOTYPE #X-09  |  PRE-RELEASE", fill=(226, 232, 240), font=f_lbl)
    return img


def get_sample_assets() -> dict[str, tuple[str, Image.Image]]:
    """Return dictionary mapping display name -> (filename, PIL.Image)."""
    return {
        "Executive Merger Slide (Light Document)": (
            "Q4_Merger_Briefing.png",
            generate_confidential_slide(),
        ),
        "Crypto-Enclave Blueprint (Dark Schematic)": (
            "NextGen_Chip_Blueprint.png",
            generate_technical_blueprint(),
        ),
        "Hardware Prototype Photo (Continuous Tone)": (
            "Prototype_Lab_Photo.png",
            generate_prototype_photo(),
        ),
    }
