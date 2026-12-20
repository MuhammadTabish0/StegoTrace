"""Pure-Python systematic Reed-Solomon codec over GF(2^8).

Uses the standard AES/QR/DVB-compatible primitive polynomial:
    p(x) = x^8 + x^4 + x^3 + x^2 + 1  (0x11D), generator alpha = 2, fcr = 0.

Default configuration for StegoTrace: RS(32, 18) with 14 parity bytes,
capable of correcting up to t = 7 corrupted bytes (21.9% byte error rate).
"""

from __future__ import annotations

from dataclasses import dataclass

PRIM_POLY = 0x11D

# Precomputed exponential and logarithm lookup tables for GF(2^8)
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256

_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= PRIM_POLY
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def gf_div(a: int, b: int) -> int:
    if b == 0:
        raise ZeroDivisionError("Division by zero in GF(2^8)")
    if a == 0:
        return 0
    return _GF_EXP[(_GF_LOG[a] - _GF_LOG[b]) % 255]


def gf_pow(a: int, power: int) -> int:
    if a == 0:
        return 1 if power == 0 else 0
    return _GF_EXP[(_GF_LOG[a] * power) % 255]


def gf_inv(a: int) -> int:
    if a == 0:
        raise ZeroDivisionError("Inverse of zero in GF(2^8)")
    return _GF_EXP[255 - _GF_LOG[a]]


def _poly_mul_desc(p: list[int], q: list[int]) -> list[int]:
    """Multiply two polynomials stored highest-degree first."""
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a == 0:
            continue
        for j, b in enumerate(q):
            out[i + j] ^= gf_mul(a, b)
    return out


def _poly_eval_desc(poly: list[int], x: int) -> int:
    """Horner evaluation for polynomial stored highest-degree first."""
    acc = 0
    for coeff in poly:
        acc = gf_mul(acc, x) ^ coeff
    return acc


def _poly_eval_asc(poly: list[int], x: int) -> int:
    """Evaluate polynomial stored lowest-degree first: poly[0] + poly[1]*x + ..."""
    acc = 0
    x_pow = 1
    for coeff in poly:
        if coeff:
            acc ^= gf_mul(coeff, x_pow)
        x_pow = gf_mul(x_pow, x)
    return acc


def _generator_poly(nsym: int) -> list[int]:
    """Build generator polynomial prod_{i=0}^{nsym-1} (x - alpha^i), highest-degree first."""
    g = [1]
    for i in range(nsym):
        g = _poly_mul_desc(g, [1, _GF_EXP[i]])
    return g


class ReedSolomonError(ValueError):
    """Raised when a Reed-Solomon codeword contains more errors than correctable."""


@dataclass(frozen=True)
class RSDecodeResult:
    data: bytes
    errors_corrected: int
    error_positions: tuple[int, ...]


class ReedSolomonCodec:
    """Systematic Reed-Solomon(n, k) codec over GF(2^8) with nsym = n - k parity bytes."""

    def __init__(self, nsym: int = 14) -> None:
        if nsym < 2 or nsym % 2 != 0 or nsym >= 254:
            raise ValueError("nsym must be an even integer in [2, 252]")
        self.nsym = nsym
        self.max_errors = nsym // 2
        self._gen = _generator_poly(nsym)

    def encode(self, data: bytes) -> bytes:
        if len(data) + self.nsym > 255:
            raise ValueError("Message + parity exceeds GF(2^8) block limit (255 bytes)")
        # Systematic polynomial division of data(x) * x^nsym by g(x)
        buf = bytearray(data) + bytearray(self.nsym)
        gen = self._gen
        for i in range(len(data)):
            coef = buf[i]
            if coef != 0:
                for j in range(1, len(gen)):
                    buf[i + j] ^= gf_mul(gen[j], coef)
        return bytes(data) + bytes(buf[len(data) :])

    def _syndromes(self, msg: list[int]) -> list[int]:
        return [_poly_eval_desc(msg, _GF_EXP[i]) for i in range(self.nsym)]

    def _berlekamp_massey(self, synd: list[int]) -> list[int]:
        """Compute error locator polynomial Lambda(x) in ascending powers [1, L1, ...]."""
        err_loc = [1]
        old_loc = [1]
        for i in range(self.nsym):
            delta = synd[i]
            for j in range(1, len(err_loc)):
                delta ^= gf_mul(err_loc[j], synd[i - j])
            old_loc = [0] + old_loc  # multiply old_loc by x
            if delta != 0:
                if len(old_loc) > len(err_loc):
                    new_loc = [gf_mul(c, delta) for c in old_loc]
                    inv_delta = gf_inv(delta)
                    old_loc = [gf_mul(c, inv_delta) for c in err_loc]
                    err_loc = new_loc
                scale = delta
                if len(old_loc) > len(err_loc):
                    err_loc.extend([0] * (len(old_loc) - len(err_loc)))
                for j, c in enumerate(old_loc):
                    err_loc[j] ^= gf_mul(scale, c)
        # Strip trailing high-degree zeros
        while len(err_loc) > 1 and err_loc[-1] == 0:
            err_loc.pop()
        return err_loc

    def decode(self, codeword: bytes) -> RSDecodeResult:
        n = len(codeword)
        if n <= self.nsym or n > 255:
            raise ValueError(f"Invalid codeword length {n} for nsym={self.nsym}")

        msg = list(codeword)
        synd = self._syndromes(msg)
        if max(synd) == 0:
            return RSDecodeResult(
                data=bytes(msg[: n - self.nsym]),
                errors_corrected=0,
                error_positions=(),
            )

        err_loc = self._berlekamp_massey(synd)
        num_errs = len(err_loc) - 1
        if num_errs == 0 or num_errs > self.max_errors:
            raise ReedSolomonError(
                f"Uncorrectable errors detected (locator degree={num_errs}, max={self.max_errors})"
            )

        # Chien search: find powers p in [0, n-1] where Lambda(alpha^{-p}) == 0
        err_powers: list[int] = []
        for p in range(n):
            x_inv = _GF_EXP[(255 - p) % 255]
            if _poly_eval_asc(err_loc, x_inv) == 0:
                err_powers.append(p)

        if len(err_powers) != num_errs:
            raise ReedSolomonError(
                f"Chien search root mismatch ({len(err_powers)} roots for degree {num_errs})"
            )

        # Compute Omega(x) = S(x) * Lambda(x) mod x^nsym (ascending powers)
        omega = [0] * self.nsym
        for i in range(self.nsym):
            s_i = synd[i]
            if s_i == 0:
                continue
            for j, lam_j in enumerate(err_loc):
                if i + j < self.nsym and lam_j:
                    omega[i + j] ^= gf_mul(s_i, lam_j)

        # Formal derivative Lambda'(x) in GF(2^8): keep odd terms shifted down by 1
        err_loc_deriv = [
            err_loc[i] if i % 2 == 1 else 0 for i in range(1, len(err_loc))
        ]
        # Note: err_loc_deriv[k] is coefficient of x^k (non-zero only for even k)

        corrected_indices: list[int] = []
        for p in err_powers:
            x_k = _GF_EXP[p % 255]
            x_inv = _GF_EXP[(255 - p) % 255]
            num = gf_mul(x_k, _poly_eval_asc(omega, x_inv))
            den = _poly_eval_asc(err_loc_deriv, x_inv)
            if den == 0:
                raise ReedSolomonError("Zero denominator in Forney algorithm")
            magnitude = gf_div(num, den)
            byte_idx = n - 1 - p
            msg[byte_idx] ^= magnitude
            corrected_indices.append(byte_idx)

        # Final syndrome verification prevents silent miscorrection
        if max(self._syndromes(msg)) != 0:
            raise ReedSolomonError("Post-correction syndrome check failed")

        return RSDecodeResult(
            data=bytes(msg[: n - self.nsym]),
            errors_corrected=len(corrected_indices),
            error_positions=tuple(sorted(corrected_indices)),
        )
