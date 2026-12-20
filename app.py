"""StegoTrace — Invisible Leak-Tracing Watermarks.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image

from stegotrace.attacks import (
    attack_jpeg,
    attack_resize,
    attack_social_media,
)
from stegotrace.crypto_payload import (
    DerivedKeys,
    derive_keys,
    normalize_short_tag,
)
from stegotrace.dwt_dct import (
    embed_watermark,
    extract_watermark,
)
from stegotrace.metrics import compute_psnr, compute_ssim
from stegotrace.registry import LeakRegistry
from stegotrace.sample_assets import get_sample_assets

# ---------------------------------------------------------------------------
# Page Setup & Minimal Styling
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="StegoTrace",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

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
        max-width: 1080px;
        padding-top: 1.5rem !important;
        padding-bottom: 3.5rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #111114 !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 12px !important;
        padding: 1.15rem 1.25rem !important;
    }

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
    .nav-divider {
        border: none;
        border-top: 1px solid rgba(255, 255, 255, 0.07);
        margin: 0.65rem 0 1.65rem 0;
    }
    .page-title {
        font-size: 1.75rem;
        font-weight: 600;
        letter-spacing: -0.03em;
        line-height: 1.2;
        color: #FAFAFA;
        margin: 0 0 0.35rem 0;
    }
    .page-lead {
        font-size: 0.94rem;
        color: #A1A1AA;
        line-height: 1.5;
        margin: 0 0 1.4rem 0;
        max-width: 620px;
    }
    .section-label {
        font-size: 0.76rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #71717A;
        margin: 0.85rem 0 0.4rem 0;
    }
    .section-label:first-child {
        margin-top: 0.1rem;
    }

    .verdict-box {
        background: #141418;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 1.15rem 1.25rem;
        margin-top: 0.85rem;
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
        font-size: 0.74rem;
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
        font-size: 0.88rem;
        color: #A1A1AA;
        margin: 0;
    }
    .meta-row {
        display: flex;
        flex-wrap: wrap;
        gap: 1.5rem;
        margin-top: 0.9rem;
        padding-top: 0.85rem;
        border-top: 1px solid rgba(255, 255, 255, 0.07);
        font-size: 0.82rem;
    }
    .meta-item span {
        display: block;
        color: #71717A;
        font-size: 0.70rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.15rem;
    }
    .meta-item strong {
        color: #F4F4F5;
        font-weight: 500;
        font-family: 'JetBrains Mono', monospace;
    }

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
# Helpers & State
# ---------------------------------------------------------------------------
SAMPLE_LABELS = {
    "Sample Slide": "Executive Merger Slide (Light Document)",
    "Sample Blueprint": "Crypto-Enclave Blueprint (Dark Schematic)",
    "Sample Photo": "Hardware Prototype Photo (Continuous Tone)",
}

PROTECTION_LEVELS = {
    "Light": 22.0,
    "Balanced": 28.0,
    "Strong": 34.0,
    "Maximum": 42.0,
}

SIMULATED_CHANNELS = {
    "None": lambda img: img,
    "WhatsApp / Messaging": attack_social_media,
    "Heavy Compression": lambda img: attack_jpeg(img, 50),
    "Half Size": lambda img: attack_resize(img, 0.50),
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


if "passphrase" not in st.session_state:
    st.session_state.passphrase = "Helios-InfoSec-2026!"
if "protection_level" not in st.session_state:
    st.session_state.protection_level = "Balanced"
if "issued_copies" not in st.session_state:
    st.session_state.issued_copies = []

registry = get_registry()

# ---------------------------------------------------------------------------
# Top Navigation Bar
# ---------------------------------------------------------------------------
nav_l, nav_c, nav_r = st.columns([2.0, 3.8, 1.2], vertical_alignment="center")

with nav_l:
    st.markdown(
        '<div class="wordmark">'
        '<span class="wordmark-mark">ST</span>'
        "<span>StegoTrace</span>"
        "</div>",
        unsafe_allow_html=True,
    )

with nav_c:
    active_tab = st.segmented_control(
        "Navigation",
        options=["Protect", "Trace", "History"],
        default="Protect",
        label_visibility="collapsed",
        key="workspace_nav",
    )
    if active_tab is None:
        active_tab = "Protect"

with nav_r:
    with st.popover("Settings", use_container_width=True):
        new_pass = st.text_input(
            "Secret Passphrase",
            value=st.session_state.passphrase,
            type="password",
            help="Used to lock and unlock invisible watermarks. Keep this private.",
        )
        if new_pass.strip():
            st.session_state.passphrase = new_pass

        st.session_state.protection_level = st.select_slider(
            "Protection Strength",
            options=list(PROTECTION_LEVELS.keys()),
            value=st.session_state.protection_level,
            help="Stronger settings survive heavier compression while keeping images clean.",
        )

        st.divider()
        if st.button("Clear History", use_container_width=True):
            registry.clear_all()
            st.session_state.issued_copies = []
            st.session_state.pop("last_trace_sig", None)
            st.toast("History cleared.")
            st.rerun()

st.markdown('<hr class="nav-divider"/>', unsafe_allow_html=True)

keys = cached_derive_keys(st.session_state.passphrase)
strength = PROTECTION_LEVELS[st.session_state.protection_level]


# ===========================================================================
# VIEW 1: PROTECT & SHARE
# ===========================================================================
if active_tab == "Protect":
    st.markdown(
        '<h1 class="page-title">Protect &amp; Share</h1>'
        '<p class="page-lead">'
        "Create uniquely watermarked copies of an image for each recipient so any leak can be traced back to its source."
        "</p>",
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.15, 1.0], gap="large")

    with left:
        with st.container(border=True):
            st.markdown('<div class="section-label">Image</div>', unsafe_allow_html=True)
            uploaded_img = st.file_uploader(
                "Upload an image (or choose a sample below)",
                type=["png", "jpg", "jpeg", "webp"],
                key="protect_upload",
            )
            if uploaded_img is not None:
                src_name = uploaded_img.name
                src_img = Image.open(uploaded_img).convert("RGB")
            else:
                sample_pick = st.pills(
                    "Sample Image",
                    options=list(SAMPLE_LABELS.keys()),
                    default="Sample Slide",
                    label_visibility="collapsed",
                    key="protect_sample",
                ) or "Sample Slide"
                src_name, src_img = cached_samples()[SAMPLE_LABELS[sample_pick]]

            st.markdown('<div class="section-label">Recipients</div>', unsafe_allow_html=True)
            rec_df = st.data_editor(
                pd.DataFrame(
                    [
                        {"ID": "EMP-101", "Name": "Alice Chen", "Email": "alice@company.com"},
                        {"ID": "EMP-102", "Name": "Bob Vance", "Email": "bob@company.com"},
                        {"ID": "EMP-103", "Name": "Clara Diaz", "Email": "clara@company.com"},
                    ]
                ),
                num_rows="dynamic",
                use_container_width=True,
                hide_index=True,
                key="recipients_table",
            )
            create_btn = st.button("Create Protected Copies", type="primary", use_container_width=True)

    with right:
        with st.container(border=True):
            st.image(src_img, caption=src_name, use_container_width=True)

    if create_btn:
        valid = rec_df.dropna(subset=["ID", "Name"])
        if valid.empty:
            st.warning("Add at least one recipient with an ID and Name.")
        else:
            raw_bytes = image_to_png_bytes(src_img)
            created = []
            with st.spinner("Creating protected copies..."):
                for _, row in valid.iterrows():
                    tag = normalize_short_tag(str(row["ID"]))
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
                    emb = embed_watermark(
                        src_img,
                        issue_id=issue_id,
                        short_tag=tag,
                        keys=keys,
                        strength=strength,
                    )
                    psnr = compute_psnr(src_img, emb.watermarked_image)
                    ssim = compute_ssim(src_img, emb.watermarked_image)
                    registry.update_quality_metrics(issue_id, psnr, ssim)
                    created.append(
                        {
                            "issue_id": issue_id,
                            "tag": tag,
                            "name": name,
                            "email": email,
                            "filename": f"{Path(src_name).stem}_{tag}_copy{issue_id}.png",
                            "png_bytes": image_to_png_bytes(emb.watermarked_image),
                        }
                    )
            st.session_state.issued_copies = created
            st.toast(f"Created {len(created)} protected copies.")

    if st.session_state.issued_copies:
        st.write("")
        with st.container(border=True):
            hdr_l, hdr_r = st.columns([3.0, 1.1], vertical_alignment="center")
            hdr_l.markdown(f"**{len(st.session_state.issued_copies)} Protected Copies Ready**")
            zbuf = io.BytesIO()
            with zipfile.ZipFile(zbuf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                for item in st.session_state.issued_copies:
                    zf.writestr(item["filename"], item["png_bytes"])
            hdr_r.download_button(
                "Download All (ZIP)",
                data=zbuf.getvalue(),
                file_name="protected_copies.zip",
                mime="application/zip",
                use_container_width=True,
            )

            for item in st.session_state.issued_copies:
                c1, c2, c3 = st.columns([2.5, 1.5, 1.0], vertical_alignment="center")
                c1.markdown(f"**{item['name']}** &nbsp; `{item['tag']}`")
                c2.caption(f"Copy #{item['issue_id']}")
                c3.download_button(
                    "Download",
                    data=item["png_bytes"],
                    file_name=item["filename"],
                    mime="image/png",
                    key=f"dl_{item['issue_id']}",
                    use_container_width=True,
                )


# ===========================================================================
# VIEW 2: TRACE A LEAK
# ===========================================================================
elif active_tab == "Trace":
    st.markdown(
        '<h1 class="page-title">Trace a Leak</h1>'
        '<p class="page-lead">'
        "Upload a leaked, compressed, or resized image to identify whose copy it came from."
        "</p>",
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.0, 1.25], gap="large")

    with left:
        with st.container(border=True):
            st.markdown('<div class="section-label">Suspected Image</div>', unsafe_allow_html=True)
            up_file = st.file_uploader(
                "Upload PNG, JPG, or WEBP",
                type=["png", "jpg", "jpeg", "webp"],
                key="trace_upload",
            )
            with st.expander("Test with simulated compression", expanded=False):
                sim_choice = st.selectbox(
                    "Condition",
                    list(SIMULATED_CHANNELS.keys()),
                )
            if up_file is None:
                st.caption("Works even after messaging-app compression, resizing, or screenshots — no original image needed.")

    with right:
        with st.container(border=True):
            if up_file is not None:
                img_in = Image.open(up_file).convert("RGB")
                if sim_choice != "None":
                    img_in = SIMULATED_CHANNELS[sim_choice](img_in)
                st.image(img_in, caption=up_file.name, use_container_width=True)

                res = extract_watermark(img_in, keys=keys)
                trace_sig = (up_file.name, up_file.size, sim_choice, st.session_state.passphrase)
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
                            details=f"Matched {rec.recipient_name}" if rec else f"Matched ID {res.payload.short_tag}",
                        )
                        st.session_state["last_trace_sig"] = trace_sig

                    who = rec.recipient_name if rec else f"Recipient {res.payload.short_tag}"
                    sub = (
                        f"{rec.recipient_email} · {rec.document_name}"
                        if rec
                        else "Watermark verified, though this copy is not in the local history."
                    )
                    shared_on = rec.created_at.replace(" UTC", "") if rec else "—"

                    st.markdown(
                        f"""
                        <div class="verdict-box ok">
                            <div class="status-pill" style="color:#34D399;">
                                <span class="dot dot-ok"></span> Match Found
                            </div>
                            <div class="verdict-name">{who}</div>
                            <p class="verdict-sub">{sub}</p>
                            <div class="meta-row">
                                <div class="meta-item"><span>Recipient ID</span><strong>{res.payload.short_tag}</strong></div>
                                <div class="meta-item"><span>Copy</span><strong>#{res.payload.issue_id}</strong></div>
                                <div class="meta-item"><span>Shared On</span><strong>{shared_on}</strong></div>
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
                            details="No matching watermark found",
                        )
                        st.session_state["last_trace_sig"] = trace_sig

                    st.markdown(
                        """
                        <div class="verdict-box bad">
                            <div class="status-pill" style="color:#FB7185;">
                                <span class="dot dot-bad"></span> No Match
                            </div>
                            <div class="verdict-name">No Watermark Found</div>
                            <p class="verdict-sub">
                                This image either does not contain a watermark or was protected with a different secret passphrase.
                            </p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            else:
                st.markdown(
                    '<p style="color:#71717A; padding:3.5rem 1rem; text-align:center; margin:0;">'
                    "Upload an image on the left to identify the source."
                    "</p>",
                    unsafe_allow_html=True,
                )


# ===========================================================================
# VIEW 3: HISTORY
# ===========================================================================
else:
    st.markdown(
        '<h1 class="page-title">History</h1>'
        '<p class="page-lead">'
        "Record of protected copies you have shared and images you have checked."
        "</p>",
        unsafe_allow_html=True,
    )

    issuances = registry.list_issuances(limit=300)
    audits = registry.list_audits(limit=200)

    with st.container(border=True):
        st.markdown('<div class="section-label">Shared Copies</div>', unsafe_allow_html=True)
        if issuances:
            df_i = pd.DataFrame(
                [
                    {
                        "Copy #": r.issue_id,
                        "ID": r.short_tag,
                        "Recipient": r.recipient_name,
                        "Email": r.recipient_email,
                        "File": r.document_name,
                        "Date": r.created_at.replace(" UTC", ""),
                    }
                    for r in issuances
                ]
            )
            st.dataframe(df_i, use_container_width=True, hide_index=True)
        else:
            st.caption("No protected copies created yet.")

    st.write("")
    with st.container(border=True):
        st.markdown('<div class="section-label">Trace History</div>', unsafe_allow_html=True)
        if audits:
            df_a = pd.DataFrame(
                [
                    {
                        "Date": a.timestamp.replace(" UTC", ""),
                        "File": a.suspected_file,
                        "Result": "Match" if a.verified else "No Match",
                        "Recipient ID": a.extracted_tag or "—",
                        "Summary": a.details,
                    }
                    for a in audits
                ]
            )
            st.dataframe(df_a, use_container_width=True, hide_index=True)
        else:
            st.caption("No images checked yet.")
