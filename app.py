"""StegoTrace — Minimalist Frequency-Domain Leak-Tracing Watermark Demo.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import hashlib
import io
import zipfile
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from PIL import Image

from stegotrace.attacks import (
    attack_gaussian_noise,
    attack_jpeg,
    attack_none,
    attack_resize,
    attack_screenshot_sim,
    attack_social_media,
)
from stegotrace.crypto_payload import (
    DerivedKeys,
    derive_keys,
    normalize_short_tag,
)
from stegotrace.dwt_dct import (
    DEFAULT_CANONICAL_SIZE,
    DEFAULT_STRENGTH,
    embed_watermark,
    extract_watermark,
)
from stegotrace.lsb_baseline import embed_lsb, extract_lsb
from stegotrace.metrics import (
    compute_ber,
    compute_luminance_histograms,
    compute_psnr,
    compute_ssim,
    make_dwt_subband_grid,
    make_residual_heatmap,
)
from stegotrace.registry import LeakRegistry
from stegotrace.sample_assets import get_sample_assets

# ---------------------------------------------------------------------------
# Page Setup & Linear/Vercel-Inspired Minimal Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="StegoTrace",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

    /* Hide default Streamlit chrome for a clean product frame */
    #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"],
    [data-testid="stSidebar"], [data-testid="collapsedControl"] {
        display: none !important;
    }

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        color: #F4F4F5;
    }

    .stApp {
        background-color: #09090B;
    }

    .block-container {
        max-width: 1120px;
        padding-top: 1.5rem !important;
        padding-bottom: 3.5rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }

    /* Hairline bordered cards with generous Linear/Vercel breathing room */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #111114 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        padding: 1.15rem 1.25rem !important;
    }

    /* Clean Vercel-style primary CTA button */
    button[kind="primary"] {
        background-color: #FAFAFA !important;
        color: #09090B !important;
        border: 1px solid #FAFAFA !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        letter-spacing: -0.01em !important;
        transition: all 0.15s ease !important;
    }
    button[kind="primary"]:hover {
        background-color: #E4E4E7 !important;
        border-color: #E4E4E7 !important;
        color: #09090B !important;
    }

    /* Ghost secondary & download buttons */
    button[kind="secondary"], .stDownloadButton > button {
        background-color: rgba(255, 255, 255, 0.03) !important;
        color: #E4E4E7 !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
        font-size: 0.85rem !important;
        transition: all 0.15s ease !important;
    }
    button[kind="secondary"]:hover, .stDownloadButton > button:hover {
        background-color: rgba(255, 255, 255, 0.07) !important;
        border-color: rgba(255, 255, 255, 0.20) !important;
        color: #FAFAFA !important;
    }

    /* Typography helpers */
    .wordmark {
        font-size: 1.05rem;
        font-weight: 600;
        letter-spacing: -0.025em;
        color: #FAFAFA;
        display: inline-flex;
        align-items: center;
        gap: 0.55rem;
        padding-top: 0.35rem;
    }
    .wordmark-mark {
        width: 22px;
        height: 22px;
        border-radius: 6px;
        background: #FAFAFA;
        color: #09090B;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 0.72rem;
        font-weight: 700;
        font-family: 'JetBrains Mono', monospace;
    }
    .wordmark-tag {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        color: #71717A;
        border: 1px solid rgba(255, 255, 255, 0.09);
        padding: 0.12rem 0.45rem;
        border-radius: 999px;
    }
    .nav-divider {
        border: none;
        border-top: 1px solid rgba(255, 255, 255, 0.07);
        margin: 0.65rem 0 1.65rem 0;
    }
    .hero-h1 {
        font-size: 1.95rem;
        font-weight: 600;
        letter-spacing: -0.035em;
        line-height: 1.2;
        color: #FAFAFA;
        margin: 0 0 0.45rem 0;
    }
    .hero-lead {
        font-size: 0.96rem;
        color: #A1A1AA;
        line-height: 1.55;
        margin: 0 0 1.5rem 0;
        max-width: 660px;
    }
    .step-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.70rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #71717A;
        margin: 0.9rem 0 0.35rem 0;
    }
    .step-label:first-child {
        margin-top: 0.1rem;
    }

    /* Minimalist Verdict Card */
    .verdict-box {
        background: #141418;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 1.1rem 1.2rem;
        margin-top: 0.75rem;
    }
    .verdict-box.ok {
        border-color: rgba(16, 185, 129, 0.32);
    }
    .verdict-box.bad {
        border-color: rgba(244, 63, 94, 0.35);
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }
    .dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        display: inline-block;
    }
    .dot-ok { background: #10B981; box-shadow: 0 0 8px rgba(16, 185, 129, 0.6); }
    .dot-bad { background: #F43F5E; box-shadow: 0 0 8px rgba(244, 63, 94, 0.55); }

    .verdict-name {
        font-size: 1.45rem;
        font-weight: 600;
        letter-spacing: -0.025em;
        color: #FAFAFA;
        margin: 0.35rem 0 0.1rem 0;
    }
    .verdict-sub {
        font-size: 0.86rem;
        color: #A1A1AA;
        margin: 0;
    }
    .mono-row {
        display: flex;
        flex-wrap: wrap;
        gap: 1.25rem;
        margin-top: 0.9rem;
        padding-top: 0.85rem;
        border-top: 1px solid rgba(255, 255, 255, 0.07);
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.78rem;
    }
    .mono-item span {
        display: block;
        color: #71717A;
        font-size: 0.68rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.15rem;
    }
    .mono-item strong {
        color: #F4F4F5;
        font-weight: 500;
    }

    /* Head-to-head comparison strip */
    .compare-strip {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 0.65rem;
        margin-top: 0.75rem;
    }
    .compare-cell {
        background: #0D0D10;
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 8px;
        padding: 0.65rem 0.85rem;
    }
    .compare-title {
        font-size: 0.72rem;
        color: #71717A;
        margin-bottom: 0.25rem;
    }
    .compare-val {
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.80rem;
        font-weight: 500;
        display: flex;
        align-items: center;
        gap: 0.4rem;
    }

    /* Tighter subtle expanders */
    details {
        background: #111114 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 10px !important;
    }
    .stImage img {
        border-radius: 8px;
        border: 1px solid rgba(255, 255, 255, 0.07);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Data & Cached Operations
# ---------------------------------------------------------------------------
DEMO_RECIPIENTS = {
    "Alice Chen": {"issue_id": 101, "tag": "EMP-101", "role": "Executive Finance", "email": "alice@helios.internal"},
    "Bob Vance": {"issue_id": 102, "tag": "EMP-102", "role": "Hardware R&D", "email": "bob@helios.internal"},
    "Clara Diaz": {"issue_id": 103, "tag": "EMP-103", "role": "Corporate Legal", "email": "clara@helios.internal"},
}

ASSET_SHORT_NAMES = {
    "Prototype Photo": "Hardware Prototype Photo (Continuous Tone)",
    "Merger Slide": "Executive Merger Slide (Light Document)",
    "Chip Blueprint": "Crypto-Enclave Blueprint (Dark Schematic)",
}

DEMO_CHANNELS = {
    "WhatsApp / Slack": ("Resize 75% + Tone + JPEG Q70", attack_social_media),
    "JPEG Q50": ("Heavy lossy JPEG compression", lambda i: attack_jpeg(i, 50)),
    "Resize 50%": ("Downscaled to half resolution", lambda i: attack_resize(i, 0.50)),
    "Screenshot": ("85% display scale + JPEG Q80", attack_screenshot_sim),
    "Gaussian Noise": ("Additive noise (sigma = 8)", lambda i: attack_gaussian_noise(i, 8.0)),
    "Lossless PNG": ("No degradation (control)", attack_none),
}


@st.cache_resource
def get_registry() -> LeakRegistry:
    return LeakRegistry(Path("data/stegotrace.db"))


@st.cache_data(show_spinner=False)
def cached_derive_keys(passphrase: str) -> DerivedKeys:
    return derive_keys(passphrase)


@st.cache_data(show_spinner=False)
def cached_samples() -> dict[str, tuple[str, Image.Image]]:
    return get_sample_assets()


def image_to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG")
    return buf.getvalue()


@st.cache_data(show_spinner=False)
def run_cached_demo_embed(
    asset_label: str,
    custom_bytes: bytes | None,
    issue_id: int,
    short_tag: str,
    passphrase: str,
    strength: float,
) -> dict[str, object]:
    """Embed both DWT-DCT and LSB once per (asset, recipient, key, strength)."""
    if custom_bytes is not None:
        base_img = Image.open(io.BytesIO(custom_bytes)).convert("RGB")
    else:
        full_key = ASSET_SHORT_NAMES[asset_label]
        _, base_img = cached_samples()[full_key]

    keys = cached_derive_keys(passphrase)
    dwt_out = embed_watermark(
        base_img,
        issue_id=issue_id,
        short_tag=short_tag,
        keys=keys,
        strength=strength,
        canonical_size=DEFAULT_CANONICAL_SIZE,
    )
    lsb_img, lsb_cw = embed_lsb(base_img, issue_id=issue_id, short_tag=short_tag, keys=keys)

    return {
        "original": base_img,
        "dwt_image": dwt_out.watermarked_image,
        "dwt_cw": dwt_out.codeword,
        "lsb_image": lsb_img,
        "lsb_cw": lsb_cw,
        "psnr": compute_psnr(base_img, dwt_out.watermarked_image),
        "ssim": compute_ssim(base_img, dwt_out.watermarked_image),
    }


# ---------------------------------------------------------------------------
# Session Defaults
# ---------------------------------------------------------------------------
if "passphrase" not in st.session_state:
    st.session_state.passphrase = "Helios-InfoSec-2026!"
if "strength" not in st.session_state:
    st.session_state.strength = float(DEFAULT_STRENGTH)
if "issued_copies" not in st.session_state:
    st.session_state.issued_copies = []

registry = get_registry()

# ---------------------------------------------------------------------------
# Top Navigation Bar (Wordmark | 2-Mode Switcher | Quiet Settings Popover)
# ---------------------------------------------------------------------------
nav_l, nav_c, nav_r = st.columns([2.1, 3.6, 1.3], vertical_alignment="center")

with nav_l:
    st.markdown(
        '<div class="wordmark">'
        '<span class="wordmark-mark">ST</span>'
        '<span>StegoTrace</span>'
        '<span class="wordmark-tag">DWT · DCT</span>'
        "</div>",
        unsafe_allow_html=True,
    )

with nav_c:
    active_view = st.segmented_control(
        "Navigation",
        options=["Demo", "Workspace"],
        default="Demo",
        label_visibility="collapsed",
        key="main_nav",
    )
    if active_view is None:
        active_view = "Demo"

with nav_r:
    with st.popover("Settings", use_container_width=True):
        st.caption("Cryptographic & Signal Parameters")
        new_pass = st.text_input(
            "Master Secret Key",
            value=st.session_state.passphrase,
            type="password",
            help="Derives AES-128, HMAC-SHA256, and block-permutation keys via PBKDF2.",
        )
        if new_pass.strip():
            st.session_state.passphrase = new_pass

        st.session_state.strength = st.slider(
            "Embedding Strength (delta)",
            min_value=18.0,
            max_value=44.0,
            value=float(st.session_state.strength),
            step=2.0,
            help="Higher values survive heavier compression; 28 balances >41 dB PSNR with Q40–Q50 survival.",
        )

        derived = cached_derive_keys(st.session_state.passphrase)
        fp = hashlib.sha256(derived.mac_key).hexdigest()[:12]
        st.caption(f"Key fingerprint: `{fp}`")

        st.divider()
        if st.button("Clear Custody Registry", use_container_width=True):
            registry.clear_all()
            st.session_state.issued_copies = []
            st.toast("Registry cleared.")
            st.rerun()

st.markdown('<hr class="nav-divider"/>', unsafe_allow_html=True)

keys = cached_derive_keys(st.session_state.passphrase)
strength = float(st.session_state.strength)


# ===========================================================================
# VIEW 1: INTERACTIVE DEMO ("SHOW, DON'T TELL")
# ===========================================================================
if active_view == "Demo":
    st.markdown(
        '<h1 class="hero-h1">Trace leaked images back to the exact recipient.</h1>'
        '<p class="hero-lead">'
        "Embeds an invisible, encrypted recipient ID in the DWT-DCT frequency domain. "
        "Pick an employee and a leak channel below to see live blind extraction versus traditional LSB."
        "</p>",
        unsafe_allow_html=True,
    )

    col_ctrl, col_stage = st.columns([1.0, 1.35], gap="large")

    with col_ctrl:
        with st.container(border=True):
            st.markdown('<div class="step-label">01 · Confidential Asset</div>', unsafe_allow_html=True)
            asset_choice = st.pills(
                "Asset",
                options=list(ASSET_SHORT_NAMES.keys()),
                default="Prototype Photo",
                label_visibility="collapsed",
                key="demo_asset",
            )
            if asset_choice is None:
                asset_choice = "Prototype Photo"

            custom_bytes: bytes | None = None
            with st.expander("Or upload your own image", expanded=False):
                up = st.file_uploader(
                    "PNG, JPG, or WEBP",
                    type=["png", "jpg", "jpeg", "webp"],
                    label_visibility="collapsed",
                    key="demo_custom_upload",
                )
                if up is not None:
                    custom_bytes = up.getvalue()

            st.markdown('<div class="step-label">02 · Recipient Copy</div>', unsafe_allow_html=True)
            recipient_choice = st.pills(
                "Recipient",
                options=list(DEMO_RECIPIENTS.keys()),
                default="Bob Vance",
                label_visibility="collapsed",
                key="demo_recipient",
            )
            if recipient_choice is None:
                recipient_choice = "Bob Vance"
            rec_info = DEMO_RECIPIENTS[recipient_choice]
            st.caption(f"`{rec_info['tag']}` · {rec_info['role']} · {rec_info['email']}")

            st.markdown('<div class="step-label">03 · Simulated Leak Channel</div>', unsafe_allow_html=True)
            channel_choice = st.pills(
                "Leak Channel",
                options=list(DEMO_CHANNELS.keys()),
                default="WhatsApp / Slack",
                label_visibility="collapsed",
                key="demo_channel",
            )
            if channel_choice is None:
                channel_choice = "WhatsApp / Slack"
            chan_desc, chan_fn = DEMO_CHANNELS[channel_choice]
            st.caption(chan_desc)

            st.markdown('<div class="step-label">04 · Security Check</div>', unsafe_allow_html=True)
            wrong_key_mode = st.toggle(
                "Extract with wrong secret key",
                value=False,
                help="Proves that without the organization's master key, 48-bit HMAC verification rejects extraction.",
            )

    # Execute live watermark + leak degradation + blind extraction
    bundle = run_cached_demo_embed(
        asset_label=asset_choice,
        custom_bytes=custom_bytes,
        issue_id=rec_info["issue_id"],
        short_tag=rec_info["tag"],
        passphrase=st.session_state.passphrase,
        strength=strength,
    )
    leaked_dwt = chan_fn(bundle["dwt_image"])
    leaked_lsb = chan_fn(bundle["lsb_image"])

    extract_keys = cached_derive_keys("Wrong-Unauthorized-Key-000") if wrong_key_mode else keys
    dwt_res = extract_watermark(leaked_dwt, keys=extract_keys)
    dwt_ber = compute_ber(bundle["dwt_cw"], dwt_res.extracted_codeword) * 100.0

    lsb_res = extract_lsb(leaked_lsb, keys=extract_keys)
    lsb_ber = compute_ber(bundle["lsb_cw"], lsb_res.extracted_codeword) * 100.0

    with col_stage:
        with st.container(border=True):
            st.image(
                leaked_dwt,
                caption=(
                    f"Analyzed leak image ({leaked_dwt.width}x{leaked_dwt.height}) · "
                    f"Channel: {channel_choice}"
                ),
                use_container_width=True,
            )

            if dwt_res.verified and dwt_res.payload is not None:
                st.markdown(
                    f"""
                    <div class="verdict-box ok">
                        <div class="status-pill" style="color:#34D399;">
                            <span class="dot dot-ok"></span> Verified Leak Source
                        </div>
                        <div class="verdict-name">{recipient_choice}</div>
                        <p class="verdict-sub">{rec_info['role']} · {rec_info['email']}</p>
                        <div class="mono-row">
                            <div class="mono-item"><span>Embedded ID</span><strong>{dwt_res.payload.short_tag}</strong></div>
                            <div class="mono-item"><span>Fidelity (PSNR)</span><strong>{bundle['psnr']:.1f} dB</strong></div>
                            <div class="mono-item"><span>Channel BER</span><strong>{dwt_ber:.2f}%</strong></div>
                            <div class="mono-item"><span>RS Repaired</span><strong>{dwt_res.rs_errors_corrected} / 7 B</strong></div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                reason = (
                    "Wrong secret key rejected by 48-bit HMAC authentication."
                    if wrong_key_mode
                    else (dwt_res.error_message or "No valid cryptographic watermark detected.")
                )
                st.markdown(
                    f"""
                    <div class="verdict-box bad">
                        <div class="status-pill" style="color:#FB7185;">
                            <span class="dot dot-bad"></span> Verification Rejected
                        </div>
                        <div class="verdict-name">No Authorized Match</div>
                        <p class="verdict-sub">{reason}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # Compact head-to-head comparison strip
            dwt_dot = "dot-ok" if dwt_res.verified else "dot-bad"
            dwt_txt_col = "#34D399" if dwt_res.verified else "#FB7185"
            dwt_status = (
                f"Recovered {dwt_res.payload.short_tag} ({dwt_ber:.1f}% BER)"
                if dwt_res.verified and dwt_res.payload
                else f"Rejected ({dwt_ber:.1f}% BER)"
            )

            lsb_dot = "dot-ok" if lsb_res.verified else "dot-bad"
            lsb_txt_col = "#34D399" if lsb_res.verified else "#FB7185"
            lsb_status = (
                f"Recovered {lsb_res.payload.short_tag} ({lsb_ber:.1f}% BER)"
                if lsb_res.verified and lsb_res.payload
                else f"Destroyed ({lsb_ber:.1f}% BER)"
            )

            st.markdown(
                f"""
                <div class="compare-strip">
                    <div class="compare-cell">
                        <div class="compare-title">DWT-DCT Frequency Domain (Ours)</div>
                        <div class="compare-val" style="color:{dwt_txt_col};">
                            <span class="dot {dwt_dot}"></span> {dwt_status}
                        </div>
                    </div>
                    <div class="compare-cell">
                        <div class="compare-title">Spatial LSB Baseline</div>
                        <div class="compare-val" style="color:{lsb_txt_col};">
                            <span class="dot {lsb_dot}"></span> {lsb_status}
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # Progressive Disclosure: Forensic visuals & technical architecture hidden until requested
    st.write("")
    with st.expander("Inspect forensic layers (Perturbation heatmap, Haar DWT subbands & crypto proof)", expanded=False):
        f1, f2, f3 = st.columns(3)
        with f1:
            st.image(bundle["original"], caption="Original Asset", use_container_width=True)
        with f2:
            heatmap = make_residual_heatmap(bundle["original"], bundle["dwt_image"], amplification=25.0)
            st.image(heatmap, caption="Watermark Residual (|Orig - WM| x 25)", use_container_width=True)
        with f3:
            st.image(make_dwt_subband_grid(bundle["dwt_image"]), caption="1-Level 2D Haar DWT (LL1 top-left)", use_container_width=True)

        h_orig, h_wm = compute_luminance_histograms(bundle["original"], bundle["dwt_image"])
        fig_h = go.Figure()
        fig_h.add_trace(go.Scatter(x=list(range(256)), y=h_orig, name="Original", line=dict(color="#A1A1AA", width=1.8)))
        fig_h.add_trace(go.Scatter(x=list(range(256)), y=h_wm, name="Watermarked", line=dict(color="#6366F1", width=1.8, dash="dot")))
        fig_h.update_layout(
            height=220,
            margin=dict(l=10, r=10, t=28, b=10),
            title=dict(text="Luminance Histogram Overlay", font=dict(size=12, color="#A1A1AA")),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#0D0D10",
            font=dict(color="#A1A1AA", size=11),
            xaxis=dict(gridcolor="rgba(255,255,255,0.05)", showline=False),
            yaxis=dict(gridcolor="rgba(255,255,255,0.05)", showline=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_h, use_container_width=True)

        tag_display = f"0x{dwt_res.auth_tag_hex}" if dwt_res.auth_tag_hex else "N/A (rejected)"
        st.caption(
            f"SSIM `{bundle['ssim']:.4f}` · 48-bit HMAC Tag `{tag_display}` · "
            f"ECC `Reed-Solomon RS(32, 18)` · Canonical Grid `{DEFAULT_CANONICAL_SIZE}x{DEFAULT_CANONICAL_SIZE}` (9x redundancy)"
        )

    with st.expander("How StegoTrace works & threat model", expanded=False):
        st.markdown(
            """
            1. **Authenticated Encryption:** `issue_id` + recipient tag are authenticated with a **48-bit HMAC-SHA256** tag and encrypted via **AES-128-CTR** (key-separated via PBKDF2-HMAC-SHA256).
            2. **Error Correction:** **Reed-Solomon RS(32, 18)** over GF(2^8) repairs up to 7 corrupted bytes (21.9%) before HMAC verification.
            3. **Frequency-Domain Embedding:** A `768x768` canonical BT.601 luminance grid undergoes 1-level orthonormal **2D Haar DWT** (`LL1`) and **8x8 DCT**. Each bit is scattered 9x across key-permuted blocks using symmetric mid-frequency transpose pairs `((2,1),(1,2))` and `((3,1),(1,3))`, then bicubic-upsampled onto the native image.
            4. **Known Boundary:** Resists JPEG compression (`Q90 -> Q40`), resizing (`50% - 125%`), full-frame screenshots, noise, and blur. Heavy asymmetric cropping or phone-camera perspective warp is outside classical block-grid synchronization scope.
            """
        )


# ===========================================================================
# VIEW 2: WORKSPACE (ISSUE REAL COPIES · TRACE UPLOADED FILE · REGISTRY)
# ===========================================================================
else:
    ws_mode = st.segmented_control(
        "Workspace Mode",
        options=["Issue Copies", "Trace File", "Custody Log"],
        default="Issue Copies",
        label_visibility="collapsed",
        key="ws_subnav",
    )
    if ws_mode is None:
        ws_mode = "Issue Copies"

    st.write("")

    # --- SUB-VIEW A: ISSUE COPIES ---
    if ws_mode == "Issue Copies":
        left, right = st.columns([1.15, 1.0], gap="large")
        with left:
            with st.container(border=True):
                st.markdown('<div class="step-label">Asset</div>', unsafe_allow_html=True)
                ws_upload = st.file_uploader(
                    "Upload confidential image (or leave blank to use sample)",
                    type=["png", "jpg", "jpeg", "webp"],
                    key="ws_issue_upload",
                )
                if ws_upload is not None:
                    src_name = ws_upload.name
                    src_img = Image.open(ws_upload).convert("RGB")
                else:
                    pick = st.pills(
                        "Sample",
                        options=list(ASSET_SHORT_NAMES.keys()),
                        default="Merger Slide",
                        label_visibility="collapsed",
                        key="ws_sample_pill",
                    ) or "Merger Slide"
                    src_name, src_img = cached_samples()[ASSET_SHORT_NAMES[pick]]

                st.markdown('<div class="step-label">Recipients</div>', unsafe_allow_html=True)
                rec_df = st.data_editor(
                    pd.DataFrame(
                        [
                            {"Tag": "EMP-101", "Name": "Alice Chen", "Email": "alice@helios.internal"},
                            {"Tag": "EMP-102", "Name": "Bob Vance", "Email": "bob@helios.internal"},
                            {"Tag": "EMP-103", "Name": "Clara Diaz", "Email": "clara@helios.internal"},
                        ]
                    ),
                    num_rows="dynamic",
                    use_container_width=True,
                    hide_index=True,
                    key="ws_rec_table",
                )
                gen_btn = st.button("Generate Watermarked Copies", type="primary", use_container_width=True)

        with right:
            with st.container(border=True):
                st.image(src_img, caption=f"{src_name} ({src_img.width}x{src_img.height})", use_container_width=True)

        if gen_btn:
            valid = rec_df.dropna(subset=["Tag", "Name"])
            if valid.empty:
                st.warning("Add at least one recipient.")
            else:
                raw_bytes = image_to_png_bytes(src_img)
                created = []
                with st.spinner("Embedding encrypted frequency-domain watermarks..."):
                    for _, row in valid.iterrows():
                        tag = normalize_short_tag(str(row["Tag"]))
                        if not tag:
                            continue
                        name = str(row["Name"]).strip()
                        email = str(row.get("Email", "")).strip()
                        issue_id = registry.reserve_issue_id(
                            short_tag=tag,
                            recipient_name=name,
                            recipient_email=email,
                            document_name=src_name,
                            document_bytes=raw_bytes,
                            strength=strength,
                        )
                        emb = embed_watermark(src_img, issue_id=issue_id, short_tag=tag, keys=keys, strength=strength)
                        psnr = compute_psnr(src_img, emb.watermarked_image)
                        ssim = compute_ssim(src_img, emb.watermarked_image)
                        registry.update_quality_metrics(issue_id, psnr, ssim)
                        created.append(
                            {
                                "issue_id": issue_id,
                                "tag": tag,
                                "name": name,
                                "psnr": psnr,
                                "filename": f"{Path(src_name).stem}_{tag}_id{issue_id}.png",
                                "png_bytes": image_to_png_bytes(emb.watermarked_image),
                            }
                        )
                st.session_state.issued_copies = created
                st.toast(f"Issued {len(created)} uniquely watermarked copies.")

        if st.session_state.issued_copies:
            st.write("")
            with st.container(border=True):
                hdr_l, hdr_r = st.columns([3, 1], vertical_alignment="center")
                hdr_l.markdown(f"**{len(st.session_state.issued_copies)} Protected Copies Ready**")
                zbuf = io.BytesIO()
                with zipfile.ZipFile(zbuf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                    for c in st.session_state.issued_copies:
                        zf.writestr(c["filename"], c["png_bytes"])
                hdr_r.download_button(
                    "Download ZIP",
                    data=zbuf.getvalue(),
                    file_name="stegotrace_copies.zip",
                    mime="application/zip",
                    use_container_width=True,
                )
                for item in st.session_state.issued_copies:
                    rc1, rc2, rc3 = st.columns([2.6, 1.4, 1.0], vertical_alignment="center")
                    rc1.markdown(f"**{item['name']}** &nbsp; `{item['tag']}` · Issue `#{item['issue_id']}`")
                    rc2.caption(f"PSNR `{item['psnr']:.1f} dB`")
                    rc3.download_button(
                        "Download PNG",
                        data=item["png_bytes"],
                        file_name=item["filename"],
                        mime="image/png",
                        key=f"ws_dl_{item['issue_id']}",
                        use_container_width=True,
                    )

    # --- SUB-VIEW B: TRACE UPLOADED FILE ---
    elif ws_mode == "Trace File":
        left, right = st.columns([1.0, 1.25], gap="large")
        with left:
            with st.container(border=True):
                st.markdown('<div class="step-label">Upload Suspected Leak</div>', unsafe_allow_html=True)
                up_file = st.file_uploader(
                    "Drop any PNG, JPEG, or WEBP image",
                    type=["png", "jpg", "jpeg", "webp"],
                    key="ws_trace_upload",
                )
                with st.expander("Optional: apply extra compression before tracing", expanded=False):
                    extra_chan = st.selectbox(
                        "Degradation",
                        ["None", "WhatsApp / Slack", "JPEG Q50", "Resize 50%"],
                    )
                if up_file is None:
                    st.caption("Blind extraction requires no original image and no original dimensions.")

        with right:
            with st.container(border=True):
                if up_file is not None:
                    img_in = Image.open(up_file).convert("RGB")
                    if extra_chan != "None":
                        img_in = DEMO_CHANNELS[extra_chan][1](img_in)
                    st.image(img_in, caption=f"{up_file.name} ({img_in.width}x{img_in.height})", use_container_width=True)

                    res = extract_watermark(img_in, keys=keys)
                    trace_sig = (up_file.name, up_file.size, extra_chan, st.session_state.passphrase)
                    should_log = st.session_state.get("last_trace_sig") != trace_sig
                    if res.verified and res.payload is not None:
                        rec = registry.lookup_issue(res.payload.issue_id)
                        if should_log:
                            registry.log_audit(
                                suspected_file=up_file.name,
                                matched_issue_id=res.payload.issue_id,
                                extracted_tag=res.payload.short_tag,
                                verified=True,
                                rs_errors_corrected=res.rs_errors_corrected,
                                confidence=res.confidence,
                                details=f"Matched {rec.recipient_name}" if rec else "Standalone verified token",
                            )
                            st.session_state["last_trace_sig"] = trace_sig
                        who = rec.recipient_name if rec else f"Verified ID {res.payload.short_tag}"
                        sub = (
                            f"{rec.recipient_email} · {rec.document_name} · Issued {rec.created_at}"
                            if rec
                            else f"Issue #{res.payload.issue_id} (not present in local SQLite registry)"
                        )
                        st.markdown(
                            f"""
                            <div class="verdict-box ok">
                                <div class="status-pill" style="color:#34D399;">
                                    <span class="dot dot-ok"></span> Verified Match
                                </div>
                                <div class="verdict-name">{who}</div>
                                <p class="verdict-sub">{sub}</p>
                                <div class="mono-row">
                                    <div class="mono-item"><span>Tag</span><strong>{res.payload.short_tag}</strong></div>
                                    <div class="mono-item"><span>Issue ID</span><strong>#{res.payload.issue_id}</strong></div>
                                    <div class="mono-item"><span>Raw BER</span><strong>{(res.raw_ber or 0.0)*100:.2f}%</strong></div>
                                    <div class="mono-item"><span>HMAC Tag</span><strong>0x{res.auth_tag_hex}</strong></div>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        if should_log:
                            registry.log_audit(
                                suspected_file=up_file.name,
                                matched_issue_id=None,
                                extracted_tag=None,
                                verified=False,
                                rs_errors_corrected=0,
                                confidence=0.0,
                                details=res.error_message or "Verification failed",
                            )
                            st.session_state["last_trace_sig"] = trace_sig
                        st.markdown(
                            f"""
                            <div class="verdict-box bad">
                                <div class="status-pill" style="color:#FB7185;">
                                    <span class="dot dot-bad"></span> No Valid Watermark
                                </div>
                                <div class="verdict-name">Unverified File</div>
                                <p class="verdict-sub">{res.error_message or "Image is unwatermarked or uses a different key."}</p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                else:
                    st.markdown(
                        '<p style="color:#71717A; padding:3rem 1rem; text-align:center; margin:0;">'
                        "Upload an image on the left to extract its hidden recipient watermark."
                        "</p>",
                        unsafe_allow_html=True,
                    )

    # --- SUB-VIEW C: CUSTODY LOG ---
    else:
        issuances = registry.list_issuances(limit=300)
        audits = registry.list_audits(limit=200)

        with st.container(border=True):
            st.markdown('<div class="step-label">Issued Copies</div>', unsafe_allow_html=True)
            if issuances:
                df_i = pd.DataFrame(
                    [
                        {
                            "ID": r.issue_id,
                            "Tag": r.short_tag,
                            "Recipient": r.recipient_name,
                            "Email": r.recipient_email,
                            "Document": r.document_name,
                            "PSNR (dB)": round(r.psnr_db, 1),
                            "Issued": r.created_at,
                        }
                        for r in issuances
                    ]
                )
                st.dataframe(df_i, use_container_width=True, hide_index=True)
            else:
                st.caption("No copies issued yet. Create copies in Issue Copies.")

        st.write("")
        with st.container(border=True):
            st.markdown('<div class="step-label">Forensic Audit Trail</div>', unsafe_allow_html=True)
            if audits:
                df_a = pd.DataFrame(
                    [
                        {
                            "Timestamp": a.timestamp,
                            "File": a.suspected_file,
                            "Status": "Verified" if a.verified else "Rejected",
                            "Tag": a.extracted_tag or "-",
                            "RS Fixed": a.rs_errors_corrected,
                            "Details": a.details,
                        }
                        for a in audits
                    ]
                )
                st.dataframe(df_a, use_container_width=True, hide_index=True)
            else:
                st.caption("No uploaded files traced yet.")
