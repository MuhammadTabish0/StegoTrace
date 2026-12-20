"""Reproducible CLI robustness benchmark comparing DWT-DCT against Spatial LSB.

Run from project root:
    python scripts/run_benchmark.py --strength 34
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from stegotrace.attacks import default_benchmark_suite
from stegotrace.crypto_payload import derive_keys
from stegotrace.dwt_dct import DEFAULT_STRENGTH, embed_watermark, extract_watermark
from stegotrace.lsb_baseline import embed_lsb, extract_lsb
from stegotrace.metrics import compute_ber, compute_psnr, compute_ssim
from stegotrace.sample_assets import get_sample_assets


def run_benchmark(
    strength: float = DEFAULT_STRENGTH,
    passphrase: str = "InfoSec-Semester-2026!",
    export_dir: Path | None = None,
) -> list[dict[str, object]]:
    keys = derive_keys(passphrase)
    suite = default_benchmark_suite()
    assets = get_sample_assets()
    rows: list[dict[str, object]] = []

    for asset_name, (filename, image) in assets.items():
        wm_dwt = embed_watermark(image, issue_id=101, short_tag="EMP-101", keys=keys, strength=strength)
        wm_lsb, cw_lsb = embed_lsb(image, issue_id=101, short_tag="EMP-101", keys=keys)

        psnr_dwt = compute_psnr(image, wm_dwt.watermarked_image)
        ssim_dwt = compute_ssim(image, wm_dwt.watermarked_image)
        psnr_lsb = compute_psnr(image, wm_lsb)
        ssim_lsb = compute_ssim(image, wm_lsb)

        print(f"\n=== {asset_name} ({filename}) ===")
        print(f"DWT-DCT Quality : PSNR = {psnr_dwt:.2f} dB | SSIM = {ssim_dwt:.4f} | strength = {strength}")
        print(f"LSB Quality     : PSNR = {psnr_lsb:.2f} dB | SSIM = {ssim_lsb:.4f}")
        print(f"{'Attack':36s} | {'DWT-DCT':24s} | {'Spatial LSB':20s}")
        print("-" * 88)

        dwt_pass = 0
        lsb_pass = 0
        for atk in suite:
            atk_dwt = atk.apply_fn(wm_dwt.watermarked_image)
            res_dwt = extract_watermark(atk_dwt, keys)
            ber_dwt = compute_ber(wm_dwt.codeword, res_dwt.extracted_codeword)

            atk_lsb = atk.apply_fn(wm_lsb)
            res_lsb = extract_lsb(atk_lsb, keys)
            ber_lsb = compute_ber(cw_lsb, res_lsb.extracted_codeword)

            dwt_ok = res_dwt.verified and res_dwt.payload is not None and res_dwt.payload.issue_id == 101
            lsb_ok = res_lsb.verified and res_lsb.payload is not None and res_lsb.payload.issue_id == 101
            dwt_pass += int(dwt_ok)
            lsb_pass += int(lsb_ok)

            dwt_str = f"{'PASS' if dwt_ok else 'FAIL'} (BER {ber_dwt*100:5.2f}%, RS={res_dwt.rs_errors_corrected})"
            lsb_str = f"{'PASS' if lsb_ok else 'FAIL'} (BER {ber_lsb*100:5.2f}%)"
            print(f"{atk.name:36s} | {dwt_str:24s} | {lsb_str:20s}")

            rows.append(
                {
                    "asset": asset_name,
                    "attack": atk.name,
                    "category": atk.category,
                    "strength": strength,
                    "dwt_psnr_db": round(psnr_dwt, 2),
                    "dwt_ssim": round(ssim_dwt, 4),
                    "dwt_verified": dwt_ok,
                    "dwt_ber_pct": round(ber_dwt * 100.0, 2),
                    "dwt_rs_fixed": res_dwt.rs_errors_corrected,
                    "lsb_psnr_db": round(psnr_lsb, 2),
                    "lsb_ssim": round(ssim_lsb, 4),
                    "lsb_verified": lsb_ok,
                    "lsb_ber_pct": round(ber_lsb * 100.0, 2),
                }
            )

        print(f"Summary ({asset_name}): DWT-DCT {dwt_pass}/{len(suite)} passed | LSB {lsb_pass}/{len(suite)} passed")

    if export_dir is not None:
        export_dir.mkdir(parents=True, exist_ok=True)
        csv_path = export_dir / "benchmark_results.csv"
        json_path = export_dir / "benchmark_results.json"
        with csv_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print(f"\nExported benchmark tables to {csv_path} and {json_path}")

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="StegoTrace DWT-DCT vs LSB robustness benchmark")
    parser.add_argument("--strength", type=float, default=DEFAULT_STRENGTH)
    parser.add_argument("--export", type=str, default=None, help="Directory to save CSV/JSON results")
    args = parser.parse_args()
    run_benchmark(strength=args.strength, export_dir=Path(args.export) if args.export else None)


if __name__ == "__main__":
    main()
