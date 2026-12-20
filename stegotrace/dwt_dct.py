"""Compression-resistant DWT-DCT frequency-domain leak-tracing watermark engine.

Architecture (Canonical-Grid Residual DWT-DCT with Differential Mid-Frequency Pairs):
  1. Luminance extraction: Exact BT.601 luminance Y = 0.299 R + 0.587 G + 0.114 B.
     (Avoids Cb/Cr where JPEG 4:2:0 chroma subsampling destroys 75% of information.)
  2. Canonical grid resampling: Resample Y to canonical working resolution
     (default 768x768) so 8x8 DCT block alignment survives arbitrary image resizing
     and full-frame screenshot scaling without requiring original dimensions.
  3. 1-level Orthonormal 2D Haar DWT -> LL1 subband (384x384 -> 48x48 = 2304 blocks).
     LL1 preserves low-to-mid frequency energy that survives JPEG compression & blur.
  4. Key-seeded pseudorandom block permutation (from HKDF perm_key) scatters the
     256-bit RS(32, 18) encrypted codeword across all 2304 blocks (9x spatial repetition).
  5. Inside each 8x8 DCT block of LL1, encode the assigned bit into two symmetric
     mid-frequency transpose coefficient pairs:
       Pair 1: (2, 1) vs (1, 2)
       Pair 2: (3, 1) vs (1, 3)
     Differential pair encoding (c1 - c2) is invariant to brightness offsets and
     positive contrast scaling, and symmetric under JPEG quantization & Gaussian blur.
  6. Residual upsampling: Compute delta_Y = Y_c_wm - Y_c on the canonical grid,
     bicubic-upsample delta_Y to native (H, W), and add to RGB equally (preserving
     exact chroma and full native image sharpness).
  7. Blind extraction: Resample suspect image Y to canonical size -> Haar DWT ->
     8x8 DCT -> clipped soft-decision combining across repeated blocks ->
     Reed-Solomon(32, 18) decoding -> 48-bit HMAC verification -> AES-128-CTR decrypt.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy.fft import dctn, idctn

from stegotrace.crypto_payload import (
    CODEWORD_BITS,
    DerivedKeys,
    PayloadAuthError,
    WatermarkPayload,
    bits_to_bytes,
    bytes_to_bits,
    pack_payload,
    unpack_payload,
)

# Two symmetric mid-frequency transpose pairs inside each 8x8 DCT block of LL1
DCT_PAIRS: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = (
    ((2, 1), (1, 2)),
    ((3, 1), (1, 3)),
)

DEFAULT_CANONICAL_SIZE = 768
DEFAULT_STRENGTH = 28.0


@dataclass(frozen=True)
class EmbedOutput:
    watermarked_image: Image.Image
    codeword: bytes
    strength: float
    canonical_size: int
    redundancy: int


@dataclass(frozen=True)
class ExtractOutput:
    verified: bool
    payload: WatermarkPayload | None
    rs_errors_corrected: int
    raw_ber: float | None
    confidence: float
    auth_tag_hex: str | None
    extracted_codeword: bytes
    error_message: str | None = None


def rgb_to_luminance(rgb: np.ndarray) -> np.ndarray:
    """Compute exact BT.601 float32 luminance Y in [0, 255] from HxWx3 RGB array."""
    r = rgb[..., 0].astype(np.float32)
    g = rgb[..., 1].astype(np.float32)
    b = rgb[..., 2].astype(np.float32)
    return 0.299 * r + 0.587 * g + 0.114 * b


def haar_dwt2(channel: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Exact orthonormal 1-level 2D Haar Discrete Wavelet Transform."""
    h, w = channel.shape
    if h % 2 != 0 or w % 2 != 0:
        raise ValueError(f"Haar DWT requires even dimensions, got {h}x{w}")
    inv_sqrt2 = np.float32(1.0 / math.sqrt(2.0))
    # Row transform
    low_r = (channel[:, 0::2] + channel[:, 1::2]) * inv_sqrt2
    high_r = (channel[:, 0::2] - channel[:, 1::2]) * inv_sqrt2
    # Column transform
    ll = (low_r[0::2, :] + low_r[1::2, :]) * inv_sqrt2
    lh = (low_r[0::2, :] - low_r[1::2, :]) * inv_sqrt2
    hl = (high_r[0::2, :] + high_r[1::2, :]) * inv_sqrt2
    hh = (high_r[0::2, :] - high_r[1::2, :]) * inv_sqrt2
    return ll, lh, hl, hh


def haar_idwt2(
    ll: np.ndarray, lh: np.ndarray, hl: np.ndarray, hh: np.ndarray
) -> np.ndarray:
    """Exact orthonormal 1-level 2D Inverse Haar Discrete Wavelet Transform."""
    h2, w2 = ll.shape
    inv_sqrt2 = np.float32(1.0 / math.sqrt(2.0))
    low_r = np.empty((h2 * 2, w2), dtype=np.float32)
    high_r = np.empty((h2 * 2, w2), dtype=np.float32)

    low_r[0::2, :] = (ll + lh) * inv_sqrt2
    low_r[1::2, :] = (ll - lh) * inv_sqrt2
    high_r[0::2, :] = (hl + hh) * inv_sqrt2
    high_r[1::2, :] = (hl - hh) * inv_sqrt2

    out = np.empty((h2 * 2, w2 * 2), dtype=np.float32)
    out[:, 0::2] = (low_r + high_r) * inv_sqrt2
    out[:, 1::2] = (low_r - high_r) * inv_sqrt2
    return out


def _resample_float2d(arr: np.ndarray, target_h: int, target_w: int) -> np.ndarray:
    """High-quality bicubic resampling for a 2D float32 array via Pillow."""
    if arr.shape == (target_h, target_w):
        return arr.astype(np.float32, copy=True)
    pil_img = Image.fromarray(arr.astype(np.float32), mode="F")
    resized = pil_img.resize((target_w, target_h), resample=Image.Resampling.BICUBIC)
    return np.asarray(resized, dtype=np.float32)


def _block_permutation(num_blocks: int, perm_key: bytes) -> np.ndarray:
    """Generate deterministic key-dependent block permutation."""
    seed_int = int.from_bytes(perm_key[:16], "big")
    rng = np.random.default_rng(seed_int)
    return rng.permutation(num_blocks)


def _ll_to_blocks(ll: np.ndarray) -> tuple[np.ndarray, int, int]:
    """Split LL subband (H_ll, W_ll) into (N, 8, 8) contiguous blocks."""
    h_ll, w_ll = ll.shape
    bh, bw = h_ll // 8, w_ll // 8
    trimmed = ll[: bh * 8, : bw * 8]
    blocks = trimmed.reshape(bh, 8, bw, 8).transpose(0, 2, 1, 3).reshape(bh * bw, 8, 8)
    return blocks, bh, bw


def _blocks_to_ll(blocks: np.ndarray, bh: int, bw: int) -> np.ndarray:
    """Reassemble (N, 8, 8) blocks back into (bh*8, bw*8) LL subband."""
    return blocks.reshape(bh, bw, 8, 8).transpose(0, 2, 1, 3).reshape(bh * 8, bw * 8)


def embed_watermark(
    image: Image.Image,
    issue_id: int,
    short_tag: str,
    keys: DerivedKeys,
    strength: float = DEFAULT_STRENGTH,
    canonical_size: int = DEFAULT_CANONICAL_SIZE,
) -> EmbedOutput:
    """Embed an encrypted, RS-protected leak-tracing watermark into an RGB image."""
    if canonical_size % 16 != 0 or canonical_size < 256:
        raise ValueError("canonical_size must be a multiple of 16 and >= 256")
    if strength <= 0:
        raise ValueError("strength must be positive")

    rgb_img = image.convert("RGB")
    rgb = np.asarray(rgb_img, dtype=np.float32)
    orig_h, orig_w = rgb.shape[:2]

    codeword = pack_payload(issue_id=issue_id, short_tag=short_tag, keys=keys)
    bits = bytes_to_bits(codeword)  # 256 bits

    y_native = rgb_to_luminance(rgb)
    y_canon = _resample_float2d(y_native, canonical_size, canonical_size)

    ll, lh, hl, hh = haar_dwt2(y_canon)
    blocks, bh, bw = _ll_to_blocks(ll)
    num_blocks = blocks.shape[0]
    if num_blocks < CODEWORD_BITS:
        raise ValueError(
            f"Canonical grid has only {num_blocks} blocks; need >= {CODEWORD_BITS}"
        )

    # Batch 2D orthonormal DCT over all 8x8 blocks simultaneously
    dct_blocks = dctn(blocks, type=2, axes=(1, 2), norm="ortho")

    perm = _block_permutation(num_blocks, keys.perm_key)
    redundancy = num_blocks // CODEWORD_BITS
    usable_blocks = redundancy * CODEWORD_BITS

    # Max per-coefficient cap preserves visual smoothness on extreme high-contrast edges
    max_half_shift = max(2.2 * strength, 55.0)

    for slot in range(usable_blocks):
        block_idx = int(perm[slot])
        bit = bits[slot % CODEWORD_BITS]
        sign = 1.0 if bit == 1 else -1.0
        blk = dct_blocks[block_idx]

        for (u1, v1), (u2, v2) in DCT_PAIRS:
            c1 = float(blk[u1, v1])
            c2 = float(blk[u2, v2])
            diff = c1 - c2
            signed_margin = sign * diff
            if signed_margin < strength:
                needed_half = 0.5 * (strength - signed_margin)
                shift = min(needed_half, max_half_shift)
                blk[u1, v1] = c1 + sign * shift
                blk[u2, v2] = c2 - sign * shift

    wm_blocks = idctn(dct_blocks, type=2, axes=(1, 2), norm="ortho").astype(np.float32)
    ll_wm = _blocks_to_ll(wm_blocks, bh, bw)
    y_canon_wm = haar_idwt2(ll_wm, lh, hl, hh)

    # Compute pure low-mid frequency residual on canonical grid & upsample to native size
    delta_canon = y_canon_wm - y_canon
    delta_native = _resample_float2d(delta_canon, orig_h, orig_w)

    # Adding identical delta_Y to R, G, B modifies only luminance Y while preserving Cb/Cr
    wm_rgb = np.clip(rgb + delta_native[..., None], 0.0, 255.0)
    wm_uint8 = np.rint(wm_rgb).astype(np.uint8)
    return EmbedOutput(
        watermarked_image=Image.fromarray(wm_uint8, mode="RGB"),
        codeword=codeword,
        strength=strength,
        canonical_size=canonical_size,
        redundancy=redundancy,
    )


def extract_watermark(
    image: Image.Image,
    keys: DerivedKeys,
    canonical_size: int = DEFAULT_CANONICAL_SIZE,
    clip_bound: float = 18.0,
) -> ExtractOutput:
    """Blindly extract and cryptographically verify a leak-tracing watermark."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    y_native = rgb_to_luminance(rgb)
    y_canon = _resample_float2d(y_native, canonical_size, canonical_size)

    ll, _, _, _ = haar_dwt2(y_canon)
    blocks, _, _ = _ll_to_blocks(ll)
    num_blocks = blocks.shape[0]

    dct_blocks = dctn(blocks, type=2, axes=(1, 2), norm="ortho")
    perm = _block_permutation(num_blocks, keys.perm_key)
    redundancy = num_blocks // CODEWORD_BITS
    usable_blocks = redundancy * CODEWORD_BITS

    # Clipped, saturation-aware soft-decision accumulation across repeated blocks
    bit_scores = np.zeros(CODEWORD_BITS, dtype=np.float64)
    weight_sums = np.zeros(CODEWORD_BITS, dtype=np.float64)
    pair_count = len(DCT_PAIRS)

    for slot in range(usable_blocks):
        block_idx = int(perm[slot])
        bit_pos = slot % CODEWORD_BITS
        blk = dct_blocks[block_idx]

        # Orthonormal DC = 16 * mean(Y). Downweight saturated white/black blocks
        # where brightness clipping destroys watermark symmetry.
        mean_y = float(blk[0, 0]) / 16.0
        weight = 0.2 if (mean_y >= 247.0 or mean_y <= 8.0) else 1.0

        blk_sum = 0.0
        for (u1, v1), (u2, v2) in DCT_PAIRS:
            diff = float(blk[u1, v1] - blk[u2, v2])
            # Huber-style clipping prevents a single sharp edge block from overpowering copies
            blk_sum += max(-clip_bound, min(clip_bound, diff))
        bit_scores[bit_pos] += weight * (blk_sum / pair_count)
        weight_sums[bit_pos] += weight

    mean_scores = bit_scores / np.maximum(weight_sums, 1e-6)
    hard_bits = [1 if s >= 0.0 else 0 for s in mean_scores]
    extracted_cw = bits_to_bytes(hard_bits)

    # Normalized signal-to-noise confidence in [0, 1]
    mean_abs = float(np.mean(np.abs(mean_scores)))
    confidence = float(min(1.0, mean_abs / (clip_bound * 0.85)))

    try:
        unpacked = unpack_payload(extracted_cw, keys=keys)
        # Re-encode verified payload to compute true raw channel BER before RS correction
        true_cw = pack_payload(
            issue_id=unpacked.payload.issue_id,
            short_tag=unpacked.payload.short_tag,
            keys=keys,
        )
        true_bits = bytes_to_bits(true_cw)
        bit_errors = sum(1 for a, b in zip(hard_bits, true_bits) if a != b)
        raw_ber = bit_errors / CODEWORD_BITS
        # Boost confidence slightly with low raw BER when cryptographically verified
        verified_conf = float(min(1.0, 0.5 * confidence + 0.5 * (1.0 - raw_ber)))
        return ExtractOutput(
            verified=True,
            payload=unpacked.payload,
            rs_errors_corrected=unpacked.rs_errors_corrected,
            raw_ber=raw_ber,
            confidence=verified_conf,
            auth_tag_hex=unpacked.auth_tag_hex,
            extracted_codeword=extracted_cw,
        )
    except PayloadAuthError as exc:
        return ExtractOutput(
            verified=False,
            payload=None,
            rs_errors_corrected=0,
            raw_ber=None,
            confidence=0.0,
            auth_tag_hex=None,
            extracted_codeword=extracted_cw,
            error_message=str(exc),
        )
