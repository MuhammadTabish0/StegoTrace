"""Cryptographic payload packing, AES-SIV-style AEAD, and key derivation.

Security architecture:
  1. Key Derivation: PBKDF2-HMAC-SHA256 (100,000 iterations) derives a 256-bit
     master key from the operator passphrase, then HKDF-style domain separation
     produces three independent keys:
       - enc_key  (16 bytes): AES-128-CTR encryption key
       - mac_key  (32 bytes): HMAC-SHA256 authentication key
       - perm_key (32 bytes): PRNG seed for secret DCT block permutation
  2. Authenticated Payload (18 bytes = 144 bits):
       Plaintext P (12 bytes) = issue_id (4B uint32) || short_tag (8B UTF-8 padded)
       Tag T       (6 bytes)  = HMAC-SHA256(mac_key, b"StegoTrace-v1" || P)[:6]
       Ciphertext C(12 bytes) = AES-128-CTR(enc_key, nonce=T || 0x0000).encrypt(P)
       Wire bytes  (18 bytes) = T || C
  3. Error Correction:
       RS(32, 18) adds 14 parity bytes -> 32 bytes (256 bits) codeword,
       correcting up to 7 corrupted bytes before cryptographic verification.

Properties:
  - Confidentiality: ciphertext is indistinguishable from random noise without key.
  - Integrity & Forgery Resistance: 48-bit MAC (false-accept probability 2^-48).
  - Unlinkability / Spatial Secrecy: perm_key shuffles DCT block assignment.
"""

from __future__ import annotations

import hashlib
import hmac
import struct
from dataclasses import dataclass

from Crypto.Cipher import AES
from Crypto.Util import Counter

from stegotrace.reed_solomon import ReedSolomonCodec, ReedSolomonError

DOMAIN_SALT = b"StegoTrace-InfoSec-KDF-Salt-v1"
MAC_CONTEXT = b"StegoTrace-Payload-v1"
PLAINTEXT_LEN = 12
TAG_LEN = 6
WIRE_PAYLOAD_LEN = TAG_LEN + PLAINTEXT_LEN  # 18 bytes
RS_PARITY_BYTES = 14
CODEWORD_BYTES = WIRE_PAYLOAD_LEN + RS_PARITY_BYTES  # 32 bytes
CODEWORD_BITS = CODEWORD_BYTES * 8  # 256 bits


class PayloadAuthError(ValueError):
    """Raised when HMAC authentication fails (wrong key, tampered, or unwatermarked)."""


@dataclass(frozen=True)
class DerivedKeys:
    enc_key: bytes  # 16 bytes (AES-128)
    mac_key: bytes  # 32 bytes (HMAC-SHA256)
    perm_key: bytes  # 32 bytes (block permutation PRNG seed)


@dataclass(frozen=True)
class WatermarkPayload:
    issue_id: int
    short_tag: str


@dataclass(frozen=True)
class UnpackResult:
    payload: WatermarkPayload
    rs_errors_corrected: int
    auth_tag_hex: str


def derive_keys(passphrase: str) -> DerivedKeys:
    """Derive independent encryption, MAC, and permutation keys from a passphrase."""
    if not passphrase:
        raise ValueError("Passphrase must not be empty")
    master = hashlib.pbkdf2_hmac(
        "sha256",
        passphrase.encode("utf-8"),
        DOMAIN_SALT,
        100_000,
        dklen=32,
    )
    enc_key = hmac.new(master, b"stegotrace:enc:v1", hashlib.sha256).digest()[:16]
    mac_key = hmac.new(master, b"stegotrace:mac:v1", hashlib.sha256).digest()
    perm_key = hmac.new(master, b"stegotrace:perm:v1", hashlib.sha256).digest()
    return DerivedKeys(enc_key=enc_key, mac_key=mac_key, perm_key=perm_key)


def _aes_ctr_crypt(enc_key: bytes, tag: bytes, data: bytes) -> bytes:
    """Encrypt/decrypt 12-byte plaintext using AES-128-CTR seeded with 6-byte synthetic IV."""
    # 6-byte synthetic IV (prefix) + 2-byte zero pad = 8-byte prefix, 64-bit counter
    nonce_prefix = tag + b"\x00\x00"
    ctr = Counter.new(64, prefix=nonce_prefix, initial_value=1)
    cipher = AES.new(enc_key, AES.MODE_CTR, counter=ctr)
    return cipher.encrypt(data)


def normalize_short_tag(tag: str) -> str:
    """Normalize recipient tag to at most 8 ASCII/UTF-8 bytes."""
    cleaned = tag.strip()
    encoded = cleaned.encode("utf-8")[:8]
    return encoded.decode("utf-8", errors="ignore")


def pack_payload(
    issue_id: int,
    short_tag: str,
    keys: DerivedKeys,
    rs_codec: ReedSolomonCodec | None = None,
) -> bytes:
    """Serialize, authenticate, encrypt, and RS-encode into a 32-byte (256-bit) codeword."""
    if not (0 <= issue_id <= 0xFFFFFFFF):
        raise ValueError("issue_id must fit in uint32 (0 .. 4,294,967,295)")
    tag_bytes = normalize_short_tag(short_tag).encode("utf-8")
    tag_padded = tag_bytes.ljust(8, b"\x00")
    plaintext = struct.pack(">I", issue_id) + tag_padded  # 12 bytes

    auth_tag = hmac.new(
        keys.mac_key, MAC_CONTEXT + plaintext, hashlib.sha256
    ).digest()[:TAG_LEN]
    ciphertext = _aes_ctr_crypt(keys.enc_key, auth_tag, plaintext)
    wire = auth_tag + ciphertext  # 18 bytes

    codec = rs_codec or ReedSolomonCodec(nsym=RS_PARITY_BYTES)
    return codec.encode(wire)


def unpack_payload(
    codeword: bytes,
    keys: DerivedKeys,
    rs_codec: ReedSolomonCodec | None = None,
) -> UnpackResult:
    """RS-decode, decrypt, and verify 48-bit HMAC of a 32-byte extracted codeword."""
    if len(codeword) != CODEWORD_BYTES:
        raise ValueError(f"Expected {CODEWORD_BYTES}-byte codeword, got {len(codeword)}")

    codec = rs_codec or ReedSolomonCodec(nsym=RS_PARITY_BYTES)
    try:
        rs_res = codec.decode(codeword)
    except ReedSolomonError as exc:
        raise PayloadAuthError(f"Reed-Solomon decoding failed: {exc}") from exc

    wire = rs_res.data
    auth_tag = wire[:TAG_LEN]
    ciphertext = wire[TAG_LEN:]
    plaintext = _aes_ctr_crypt(keys.enc_key, auth_tag, ciphertext)

    expected_tag = hmac.new(
        keys.mac_key, MAC_CONTEXT + plaintext, hashlib.sha256
    ).digest()[:TAG_LEN]
    if not hmac.compare_digest(auth_tag, expected_tag):
        raise PayloadAuthError(
            "HMAC authentication failed (image unwatermarked, tampered, or wrong key)"
        )

    issue_id = struct.unpack(">I", plaintext[:4])[0]
    short_tag = plaintext[4:].rstrip(b"\x00").decode("utf-8", errors="replace")
    return UnpackResult(
        payload=WatermarkPayload(issue_id=issue_id, short_tag=short_tag),
        rs_errors_corrected=rs_res.errors_corrected,
        auth_tag_hex=auth_tag.hex(),
    )


def bytes_to_bits(data: bytes) -> list[int]:
    """Convert bytes to MSB-first list of 0/1 ints."""
    bits: list[int] = []
    for byte in data:
        for shift in range(7, -1, -1):
            bits.append((byte >> shift) & 1)
    return bits


def bits_to_bytes(bits: list[int]) -> bytes:
    """Convert MSB-first list of 0/1 ints (multiple of 8) to bytes."""
    if len(bits) % 8 != 0:
        raise ValueError("Bit length must be a multiple of 8")
    out = bytearray()
    for i in range(0, len(bits), 8):
        val = 0
        for b in bits[i : i + 8]:
            val = (val << 1) | (1 if b else 0)
        out.append(val)
    return bytes(out)
