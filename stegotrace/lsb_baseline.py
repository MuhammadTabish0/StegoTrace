"""Spatial-domain LSB steganography baseline for comparison against DWT-DCT.

Uses the exact same cryptographic + Reed-Solomon 256-bit codeword and key-seeded
pixel permutation, embedded into the Least Significant Bit of the blue channel
(with 5x spatial majority voting when space permits).

Demonstrates why naive spatial LSB achieves high PSNR on lossless PNGs but
collapses immediately under JPEG compression, scaling, or slight noise.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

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


@dataclass(frozen=True)
class LSBExtractOutput:
    verified: bool
    payload: WatermarkPayload | None
    rs_errors_corrected: int
    raw_ber: float | None
    extracted_codeword: bytes
    error_message: str | None = None


def _pixel_positions(total_pixels: int, count: int, perm_key: bytes) -> np.ndarray:
    seed_int = int.from_bytes(perm_key[16:32], "big")
    rng = np.random.default_rng(seed_int)
    return rng.choice(total_pixels, size=count, replace=False)


def embed_lsb(
    image: Image.Image,
    issue_id: int,
    short_tag: str,
    keys: DerivedKeys,
    copies: int = 5,
) -> tuple[Image.Image, bytes]:
    """Embed 256-bit encrypted RS codeword in key-permuted LSBs of the blue channel."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8).copy()
    flat_blue = rgb[..., 2].reshape(-1)
    total_pixels = flat_blue.size

    actual_copies = min(copies, max(1, total_pixels // CODEWORD_BITS))
    needed = actual_copies * CODEWORD_BITS
    if total_pixels < CODEWORD_BITS:
        raise ValueError("Image too small for 256-bit LSB payload")

    codeword = pack_payload(issue_id=issue_id, short_tag=short_tag, keys=keys)
    bits = bytes_to_bits(codeword)
    positions = _pixel_positions(total_pixels, needed, keys.perm_key)

    for slot, pos in enumerate(positions):
        bit = bits[slot % CODEWORD_BITS]
        flat_blue[pos] = (flat_blue[pos] & 0xFE) | bit

    return Image.fromarray(rgb, mode="RGB"), codeword


def extract_lsb(
    image: Image.Image,
    keys: DerivedKeys,
    copies: int = 5,
) -> LSBExtractOutput:
    """Extract and verify 256-bit encrypted RS codeword from blue-channel LSBs."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    flat_blue = rgb[..., 2].reshape(-1)
    total_pixels = flat_blue.size

    actual_copies = min(copies, max(1, total_pixels // CODEWORD_BITS))
    needed = actual_copies * CODEWORD_BITS
    positions = _pixel_positions(total_pixels, needed, keys.perm_key)

    votes = np.zeros(CODEWORD_BITS, dtype=np.int32)
    for slot, pos in enumerate(positions):
        bit = int(flat_blue[pos] & 1)
        votes[slot % CODEWORD_BITS] += 1 if bit == 1 else -1

    hard_bits = [1 if v >= 0 else 0 for v in votes]
    extracted_cw = bits_to_bytes(hard_bits)

    try:
        unpacked = unpack_payload(extracted_cw, keys=keys)
        true_cw = pack_payload(
            issue_id=unpacked.payload.issue_id,
            short_tag=unpacked.payload.short_tag,
            keys=keys,
        )
        true_bits = bytes_to_bits(true_cw)
        raw_ber = sum(1 for a, b in zip(hard_bits, true_bits) if a != b) / CODEWORD_BITS
        return LSBExtractOutput(
            verified=True,
            payload=unpacked.payload,
            rs_errors_corrected=unpacked.rs_errors_corrected,
            raw_ber=raw_ber,
            extracted_codeword=extracted_cw,
        )
    except PayloadAuthError as exc:
        return LSBExtractOutput(
            verified=False,
            payload=None,
            rs_errors_corrected=0,
            raw_ber=None,
            extracted_codeword=extracted_cw,
            error_message=str(exc),
        )
