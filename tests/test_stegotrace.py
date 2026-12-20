"""Comprehensive automated unit & robustness test suite for StegoTrace.

Run with:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import random
import tempfile
import unittest
from pathlib import Path

import numpy as np

from stegotrace.attacks import (
    attack_brightness_contrast,
    attack_gaussian_blur,
    attack_gaussian_noise,
    attack_jpeg,
    attack_none,
    attack_resize,
    attack_screenshot_sim,
    attack_social_media,
)
from stegotrace.crypto_payload import (
    CODEWORD_BYTES,
    PayloadAuthError,
    derive_keys,
    pack_payload,
    unpack_payload,
)
from stegotrace.dwt_dct import (
    embed_watermark,
    extract_watermark,
    haar_dwt2,
    haar_idwt2,
)
from stegotrace.lsb_baseline import embed_lsb, extract_lsb
from stegotrace.metrics import compute_ber, compute_psnr, compute_ssim
from stegotrace.reed_solomon import ReedSolomonCodec, ReedSolomonError
from stegotrace.registry import LeakRegistry
from stegotrace.sample_assets import (
    generate_confidential_slide,
    generate_prototype_photo,
    generate_technical_blueprint,
)


class TestReedSolomon(unittest.TestCase):
    def setUp(self) -> None:
        self.rs = ReedSolomonCodec(nsym=14)  # RS(32, 18), corrects up to 7 bytes

    def test_clean_roundtrip(self) -> None:
        msg = b"StegoTrace-18Bytes"
        self.assertEqual(len(msg), 18)
        cw = self.rs.encode(msg)
        self.assertEqual(len(cw), 32)
        res = self.rs.decode(cw)
        self.assertEqual(res.data, msg)
        self.assertEqual(res.errors_corrected, 0)

    def test_corrects_up_to_seven_byte_errors(self) -> None:
        rng = random.Random(2026)
        msg = bytes(rng.randrange(256) for _ in range(18))
        cw = self.rs.encode(msg)
        for num_errs in (1, 3, 5, 7):
            for _ in range(10):
                corrupted = bytearray(cw)
                positions = rng.sample(range(len(cw)), num_errs)
                for pos in positions:
                    corrupted[pos] ^= rng.randint(1, 255)
                res = self.rs.decode(bytes(corrupted))
                self.assertEqual(res.data, msg)
                self.assertEqual(res.errors_corrected, num_errs)

    def test_rejects_beyond_capacity(self) -> None:
        rng = random.Random(99)
        msg = bytes(rng.randrange(256) for _ in range(18))
        cw = bytearray(self.rs.encode(msg))
        for pos in range(10):  # 10 errors > max 7
            cw[pos] ^= 0xA5
        with self.assertRaises(ReedSolomonError):
            self.rs.decode(bytes(cw))


class TestCryptoPayload(unittest.TestCase):
    def test_key_derivation_separation(self) -> None:
        k1 = derive_keys("MasterKey-A")
        k2 = derive_keys("MasterKey-A")
        k3 = derive_keys("MasterKey-B")
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1.enc_key, k3.enc_key)
        self.assertNotEqual(k1.enc_key, k1.mac_key[:16])
        self.assertNotEqual(k1.mac_key, k1.perm_key)

    def test_pack_unpack_and_tamper_resistance(self) -> None:
        keys = derive_keys("SecretOrgPassphrase!")
        wrong_keys = derive_keys("WrongPassphrase!")

        cw1 = pack_payload(42, "EMP-042", keys)
        cw2 = pack_payload(43, "EMP-042", keys)
        self.assertEqual(len(cw1), CODEWORD_BYTES)
        # Distinct issue IDs produce completely distinct authenticated ciphertexts
        self.assertNotEqual(cw1[:18], cw2[:18])

        res = unpack_payload(cw1, keys)
        self.assertEqual(res.payload.issue_id, 42)
        self.assertEqual(res.payload.short_tag, "EMP-042")
        self.assertEqual(res.rs_errors_corrected, 0)

        # Wrong key must fail 48-bit HMAC
        with self.assertRaises(PayloadAuthError):
            unpack_payload(cw1, wrong_keys)

    def test_recovers_from_bit_flips_via_rs(self) -> None:
        keys = derive_keys("SecretOrgPassphrase!")
        cw = bytearray(pack_payload(999, "ALICE", keys))
        for idx in (0, 5, 11, 17, 23, 29):  # 6 corrupted bytes
            cw[idx] ^= 0xFF
        res = unpack_payload(bytes(cw), keys)
        self.assertEqual(res.payload.issue_id, 999)
        self.assertEqual(res.payload.short_tag, "ALICE")
        self.assertEqual(res.rs_errors_corrected, 6)


class TestHaarDWT(unittest.TestCase):
    def test_orthonormal_invertibility_and_parseval(self) -> None:
        rng = np.random.default_rng(7)
        x = rng.uniform(0.0, 255.0, size=(128, 128)).astype(np.float32)
        ll, lh, hl, hh = haar_dwt2(x)
        rec = haar_idwt2(ll, lh, hl, hh)
        self.assertLess(float(np.max(np.abs(x - rec))), 1e-3)

        energy_in = float(np.sum(x.astype(np.float64) ** 2))
        energy_out = float(
            np.sum(ll.astype(np.float64) ** 2)
            + np.sum(lh.astype(np.float64) ** 2)
            + np.sum(hl.astype(np.float64) ** 2)
            + np.sum(hh.astype(np.float64) ** 2)
        )
        self.assertAlmostEqual(energy_in, energy_out, delta=energy_in * 1e-5)


class TestDWTDCTWatermarkEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.keys = derive_keys("StegoTrace-Test-Key-2026!")
        cls.wrong_keys = derive_keys("Attacker-Wrong-Key!")
        cls.photo = generate_prototype_photo()
        cls.blueprint = generate_technical_blueprint()
        cls.slide = generate_confidential_slide()

    def test_imperceptibility_and_zero_false_positives(self) -> None:
        for img in (self.photo, self.blueprint, self.slide):
            # Clean unwatermarked image must never verify
            clean_res = extract_watermark(img, self.keys)
            self.assertFalse(clean_res.verified)

            emb = embed_watermark(img, issue_id=12, short_tag="EMP-012", keys=self.keys)
            psnr = compute_psnr(img, emb.watermarked_image)
            ssim = compute_ssim(img, emb.watermarked_image)
            self.assertGreater(psnr, 38.0)
            self.assertGreater(ssim, 0.96)

            # Wrong key must never verify
            wrong_res = extract_watermark(emb.watermarked_image, self.wrong_keys)
            self.assertFalse(wrong_res.verified)

    def test_multi_recipient_separation(self) -> None:
        emb_a = embed_watermark(self.photo, issue_id=101, short_tag="ALICE", keys=self.keys)
        emb_b = embed_watermark(self.photo, issue_id=102, short_tag="BOB", keys=self.keys)

        res_a = extract_watermark(attack_jpeg(emb_a.watermarked_image, 70), self.keys)
        res_b = extract_watermark(attack_jpeg(emb_b.watermarked_image, 70), self.keys)
        self.assertTrue(res_a.verified and res_b.verified)
        assert res_a.payload is not None and res_b.payload is not None
        self.assertEqual((res_a.payload.issue_id, res_a.payload.short_tag), (101, "ALICE"))
        self.assertEqual((res_b.payload.issue_id, res_b.payload.short_tag), (102, "BOB"))

    def test_robustness_against_leak_attacks(self) -> None:
        emb = embed_watermark(self.photo, issue_id=555, short_tag="EMP-555", keys=self.keys)
        attacks = [
            ("PNG", attack_none),
            ("JPEG Q90", lambda i: attack_jpeg(i, 90)),
            ("JPEG Q75", lambda i: attack_jpeg(i, 75)),
            ("JPEG Q60", lambda i: attack_jpeg(i, 60)),
            ("JPEG Q50", lambda i: attack_jpeg(i, 50)),
            ("Resize 75%", lambda i: attack_resize(i, 0.75)),
            ("Resize 50%", lambda i: attack_resize(i, 0.50)),
            ("Upscale 125%", lambda i: attack_resize(i, 1.25)),
            ("Noise sigma=10", lambda i: attack_gaussian_noise(i, 10.0)),
            ("Blur r=1.0", lambda i: attack_gaussian_blur(i, 1.0)),
            ("Tone shift", lambda i: attack_brightness_contrast(i, 1.12, 1.15)),
            ("Screenshot", attack_screenshot_sim),
            ("Social Media", attack_social_media),
        ]
        for name, fn in attacks:
            with self.subTest(attack=name):
                degraded = fn(emb.watermarked_image)
                res = extract_watermark(degraded, self.keys)
                self.assertTrue(res.verified, f"Failed under {name}: {res.error_message}")
                assert res.payload is not None
                self.assertEqual(res.payload.issue_id, 555)
                self.assertEqual(res.payload.short_tag, "EMP-555")

    def test_lsb_baseline_breaks_under_jpeg_q90(self) -> None:
        wm_lsb, cw = embed_lsb(self.photo, issue_id=77, short_tag="EMP-077", keys=self.keys)
        clean = extract_lsb(attack_none(wm_lsb), self.keys)
        self.assertTrue(clean.verified)
        self.assertEqual(compute_ber(cw, clean.extracted_codeword), 0.0)

        jpeg90 = extract_lsb(attack_jpeg(wm_lsb, 90), self.keys)
        self.assertFalse(jpeg90.verified)
        self.assertGreater(compute_ber(cw, jpeg90.extracted_codeword), 0.30)


class TestLeakRegistry(unittest.TestCase):
    def test_issuance_lookup_and_audit_log(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db = LeakRegistry(Path(tmpdir) / "test.db")
            issue_id = db.reserve_issue_id(
                short_tag="EMP-101",
                recipient_name="Alice Chen",
                recipient_email="alice@corp.local",
                document_name="Merger_Deck.png",
                document_bytes=b"fake-doc-bytes",
                department="Finance",
                strength=34.0,
            )
            db.update_quality_metrics(issue_id, psnr_db=40.5, ssim=0.975)

            rec = db.lookup_issue(issue_id)
            self.assertIsNotNone(rec)
            assert rec is not None
            self.assertEqual(rec.recipient_name, "Alice Chen")
            self.assertAlmostEqual(rec.psnr_db, 40.5)

            db.log_audit(
                suspected_file="leaked_whatsapp.jpg",
                matched_issue_id=issue_id,
                extracted_tag="EMP-101",
                verified=True,
                rs_errors_corrected=1,
                confidence=0.96,
                details="Verified match",
            )
            audits = db.list_audits()
            self.assertEqual(len(audits), 1)
            self.assertTrue(audits[0].verified)
            self.assertEqual(audits[0].matched_issue_id, issue_id)


if __name__ == "__main__":
    unittest.main()
