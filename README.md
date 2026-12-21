# StegoTrace — Compression-Resistant Frequency-Domain Leak-Tracing Watermarks

**Information Security Semester Project**  
Invisible, cryptographically authenticated, compression-resistant recipient watermarking for confidential images, slides, and schematics — built in Python with an interactive **Streamlit** dashboard.

---

## 1. Problem Statement & Real-World Motivation

Organizations routinely distribute sensitive pre-release assets (board briefing slides, hardware blueprints, M&A decks, prototype photos) to multiple employees or partners. When a confidential image leaks onto the internet or via messaging apps (WhatsApp, Slack, X/Twitter), security teams need to answer: **who leaked this copy?**

Traditional **spatial-domain LSB steganography** fails completely in this threat model: simply re-saving a PNG as a high-quality JPEG (`Q90`) or resizing an image destroys the least significant bits instantly (~50% bit error rate).

**StegoTrace** solves this by embedding a unique, cryptographically signed, error-corrected recipient identifier into the **DWT-DCT frequency domain** on a **canonical luminance grid** — keeping images visually indistinguishable (**PSNR > 40 dB, SSIM > 0.97**) while surviving **JPEG compression (down to Q40–Q50), arbitrary resizing (50%–125%), full-frame screenshots, Gaussian noise, blur, and combined social-media re-encoding pipelines**.

---

## 2. System Architecture

### A. Cryptographic Payload Layer (`stegotrace/crypto_payload.py` & `reed_solomon.py`)
1. **Key Derivation & Separation:**  
   Operator master passphrase → `PBKDF2-HMAC-SHA256` (100,000 iterations) → domain-separated subkeys via HMAC:
   - `enc_key` (128-bit): AES-128-CTR payload encryption
   - `mac_key` (256-bit): HMAC-SHA256 authenticity tag
   - `perm_key` (256-bit): PRNG seed for secret DCT block permutation
2. **Authenticated Encryption (18-byte SIV-style AEAD):**
   - Plaintext `P` (12 bytes): `issue_id` (`uint32`, 4 B) || `short_tag` (8 B UTF-8 employee tag)
   - Authentication Tag `T` (6 bytes / **48 bits**): `HMAC-SHA256(mac_key, context || P)[:6]`
   - Ciphertext `C` (12 bytes): `AES-128-CTR(enc_key, nonce = T || 0x0000).encrypt(P)`
   - **Security guarantees:** Confidentiality without the key, tamper/forgery detection, and $2^{-48} \approx 3.55 \times 10^{-15}$ false-positive probability on unwatermarked images.
3. **Forward Error Correction (`stegotrace/reed_solomon.py`):**  
   Pure-Python systematic **Reed-Solomon `RS(32, 18)`** over $GF(2^8)$ (primitive polynomial `0x11D`, Berlekamp-Massey + Chien search + Forney error correction). Adds 14 parity bytes (256-bit total codeword) and repairs up to **7 completely corrupted bytes (21.9% byte error rate)** before HMAC verification.

### B. Frequency-Domain Watermark Engine (`stegotrace/dwt_dct.py`)
1. **BT.601 Luminance Isolation:** Embeds exclusively in luminance $Y = 0.299R + 0.587G + 0.114B$, avoiding JPEG `4:2:0` chroma subsampling loss.
2. **Canonical-Grid Residual Upsampling (`768 × 768`):** Computes the frequency-domain perturbation $\Delta Y_c$ on a fixed canonical working grid and bicubic-upsamples $\Delta Y$ onto the native image resolution. Native image sharpness is 100% preserved, and **blind extraction automatically realigns `8 × 8` DCT blocks after arbitrary resizing or full-frame screenshots** — without requiring the original image or original dimensions.
3. **1-Level Orthonormal 2D Haar DWT:** Decomposes $Y_c$ into `(LL1, LH1, HL1, HH1)` and targets the `LL1` approximation subband (`384 × 384` → `48 × 48 = 2,304` blocks of `8 × 8`), providing **9× spatial repetition** across key-permuted blocks.
4. **Dual Symmetric Mid-Frequency DCT Pairs:** Encodes each bit into transpose coefficient pairs `((2,1), (1,2))` and `((3,1), (1,3))` via differential sign ($c_1 - c_2 \ge +\delta$ for `1`, $\le -\delta$ for `0`). Symmetric transpose pairs share identical radial frequency, making them invariant to additive brightness offsets, positive contrast scaling, and symmetric under JPEG quantization.
5. **Clipped Soft-Decision Extraction:** Accumulates Huber-clipped signed margins across all 9 scattered copies before Reed-Solomon decoding and 48-bit HMAC authentication.

---

## 3. Project Structure

```text
├── app.py                        # Minimal Streamlit workspace (Protect, Trace, History)
├── requirements.txt              # Minimal portable Python dependencies
├── README.md                     # Documentation, architecture & viva guide
├── stegotrace/
│   ├── crypto_payload.py         # PBKDF2/HKDF key separation + AES-128-CTR + 48-bit HMAC
│   ├── reed_solomon.py           # Pure-Python GF(2^8) Reed-Solomon RS(32, 18) codec
│   ├── dwt_dct.py                # 2D Haar DWT + 8x8 DCT canonical-grid watermark engine
│   ├── lsb_baseline.py           # Spatial LSB baseline for comparative benchmarking
│   ├── attacks.py                # 14-attack leak-channel simulator (JPEG, resize, noise, etc.)
│   ├── metrics.py                # PSNR, exact SSIM, BER, residual heatmap, DWT visuals
│   ├── registry.py               # SQLite custody registry & forensic audit log
│   └── sample_assets.py          # Procedural confidential slide, blueprint & prototype photo
├── scripts/
│   └── run_benchmark.py          # Reproducible CLI benchmark exporting CSV & JSON tables
├── presentation/
│   ├── StegoTrace_Presentation.html # Single self-contained HTML (double-click to open, no server)
│   ├── StegoTrace_Presentation.pdf  # Exact 16:9 (1920x1080) 10-slide exported PDF
│   ├── build_standalone.py          # Bundles modular src/ + CSS + Chart.js + assets into 1 HTML file
│   ├── export_pdf.py                # Reproducible headless Edge -> PDF exporter
│   └── index.html                   # Modular development entry point
└── tests/
    └── test_stegotrace.py        # Automated unittest suite (RS, crypto, DWT, attacks, DB)
```

---

## 4. Quick Start

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Launch the Streamlit Web App
```bash
streamlit run app.py
```

### Run the Automated Test Suite
```bash
python -m unittest discover -s tests -v
```

### Open the Interactive Web Presentation (1920×1080)
Just double-click `presentation/StegoTrace_Presentation.html` in any browser (works completely offline over `file://` — no server required).
- Controls: Scroll / Arrow keys / Space, `G` = slide grid, `N` = speaker notes, `F` = fullscreen.

### Rebuild Single HTML & Re-Export PDF
```bash
python presentation/build_standalone.py
python presentation/export_pdf.py
```

### Run the CLI Robustness Benchmark (for Report Tables)
```bash
python scripts/run_benchmark.py --export results/
```

---

## 5. Measured Benchmark Results (`δ = 28.0`, Canonical Grid `768 × 768`)

Generated reproducibly via `python scripts/run_benchmark.py --export results/` (saved in `results/benchmark_results.csv`):

| Sample Asset | DWT-DCT PSNR | DWT-DCT SSIM | DWT-DCT Survival (14 Attacks) | Spatial LSB Survival (14 Attacks) |
|---|---:|---:|---:|---:|
| **Hardware Prototype Photo** (Continuous Tone) | **42.83 dB** | **0.9737** | **14 / 14 (100%, 0.00% BER)** | 1 / 14 (7.1%) |
| **Crypto-Enclave Blueprint** (Dark Schematic) | **40.81 dB** | **0.9730** | **14 / 14 (100%, 0.00% BER)** | 2 / 14 (14.3%) |
| **Executive Merger Slide** (Light Document) | **41.61 dB** | **0.9789** | **13 / 14 (92.9%)*** | 2 / 14 (14.3%) |

*\*On the pure-white Executive Merger Slide, extreme `+12%` brightness + `+15%` contrast pushes >70% of the slide past pixel intensity 255 (hard white blowout); all 13 other attacks — including JPEG Q50, Resize 50%, Gaussian Noise σ=10, Screenshot, and WhatsApp/Social Media — pass at **0.00% BER**.*

---

## 6. Threat Model & Honest Limitations (Viva Talking Points)

| Attack / Scenario | StegoTrace Result | Technical Reason |
|---|---|---|
| **JPEG Compression (Q90 → Q40)** | **Survives (0% post-ECC error)** | `LL1` mid-frequency pairs resist quantization + `RS(32, 18)` repairs residual bit flips |
| **WhatsApp / Slack Re-encoding** | **Survives** | Canonical-grid residual realigns `8×8` blocks blindly despite 75% downscale + Q70 JPEG |
| **Full-Frame Screenshots / Scaling (50%–125%)** | **Survives** | Resolution-independent canonical resampling |
| **Gaussian Noise ($\sigma \le 10$) & Blur ($r=1.0$)** | **Survives** | 9× spatial soft-decision averaging + symmetric radial DCT pairs |
| **Unauthorized Extraction / Forgery** | **Blocked** | Key-seeded block permutation + AES-128-CTR + 48-bit HMAC-SHA256 |
| **Heavy Arbitrary Cropping / Phone Photo of Screen** | **Known Limitation** | Asymmetric crop shifts canonical grid phase; requires geometric sync templates or neural watermarking (e.g., StegaStamp) |
| **Multi-User Collusion (Averaging Copies)** | **Future Work** | Enterprise mitigation pairs StegoTrace with Tardos anti-collusion codes |
