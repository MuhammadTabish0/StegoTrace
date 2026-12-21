import { DECK_META } from "../data/slides.js";
import { iconSvg } from "../visuals/Icons.js";
import {
  renderArchitectureSvg,
  renderGridSyncSvg,
  renderProblemFlowSvg,
} from "../visuals/Diagrams.js";

function renderTopbar(kicker) {
  return `
    <div class="slide-topbar">
      <div class="slide-kicker">
        <span class="slide-kicker-bar"></span>
        <span>${kicker}</span>
      </div>
      <div class="slide-brand-mini">
        <span class="slide-brand-box">ST</span>
        <span>${DECK_META.brand}</span>
      </div>
    </div>`;
}

function renderFooter(index, total) {
  const pad = (n) => String(n).padStart(2, "0");
  return `
    <div class="slide-footer">
      <span>${DECK_META.course}</span>
      <span>${pad(index + 1)} / ${pad(total)}</span>
    </div>`;
}

function renderHeading(slide) {
  return `
    <div class="slide-header-block">
      <h2 class="h-title">${slide.title}</h2>
      <p class="h-subtitle">${slide.subtitle}</p>
    </div>`;
}

const LAYOUT_RENDERERS = {
  hero(slide) {
    return `
      <div class="hero-split">
        <div class="hero-left-dark">
          <div style="display:flex;align-items:center;gap:12px;">
            <span class="slide-brand-box" style="background:#F0EDE8;color:#141517;width:32px;height:32px;font-size:13px;">ST</span>
            <span style="font-family:var(--font-mono);font-size:14px;letter-spacing:0.14em;text-transform:uppercase;color:#A6A49F;">
              ${slide.kicker}
            </span>
          </div>

          <div>
            <h1 class="h-display" style="color:#F7F6F3;font-size:108px;">Stego<span style="color:#A6C0C2;">Trace</span></h1>
            <div class="hero-rule"></div>
            <p class="hero-lead-dark">${slide.subtitle}</p>
          </div>

          <div class="hero-meta-grid">
            <div>
              <span>Presented By</span>
              <strong>${DECK_META.author}</strong>
            </div>
            <div>
              <span>Subject</span>
              <strong>Information Security</strong>
            </div>
            <div>
              <span>Source Code</span>
              <strong style="font-family:var(--font-mono);font-size:14.5px;color:#CFCBC4;">MuhammadTabish0/StegoTrace</strong>
            </div>
          </div>
        </div>

        <div class="hero-right-stone">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span class="ed-pill">Compression-Resistant Watermarking</span>
            <span style="font-family:var(--font-mono);font-size:14px;color:#5A5854;">01 / 10</span>
          </div>

          <div class="hero-frame-card">
            <img src="assets/sample_slide.png" alt="Protected confidential presentation slide" />
            <div class="hero-verdict-bar">
              <div>
                <div style="font-family:var(--font-mono);font-size:12.5px;font-weight:700;color:#3F5A5C;letter-spacing:0.09em;text-transform:uppercase;margin-bottom:4px;">
                  ● Verified After WhatsApp Compression
                </div>
                <div style="font-family:var(--font-display);font-size:26px;font-weight:700;color:#141517;">
                  Bob Vance <span style="font-weight:400;color:#767570;font-size:19px;">· EMP-102</span>
                </div>
              </div>
              <span class="ed-pill sage">0.00% Error</span>
            </div>
          </div>

          <div style="display:flex;justify-content:space-between;align-items:center;font-family:var(--font-mono);font-size:13.5px;color:#5A5854;">
            <span>Encrypted · Self-Healing · Blind Extraction</span>
            <span>PSNR 41–43 dB</span>
          </div>
        </div>
      </div>`;
  },

  problem(slide, index, total) {
    return `
      ${renderTopbar(slide.kicker)}
      ${renderHeading(slide)}
      <div class="problem-grid">
        <div class="ed-card" style="justify-content:center;padding:24px 28px;">
          ${renderProblemFlowSvg()}
        </div>
        <div class="problem-bottom">
          <div class="ed-card rust-soft">
            <div class="card-eyebrow" style="color:var(--accent-rust);">Why Traditional Steganography Fails</div>
            <div class="card-title">Pixel-level hiding (LSB) breaks immediately</div>
            <p class="card-body">
              Traditional LSB hides bits inside tiny pixel noise. JPEG compression treats fine noise as wasted data and throws it away — causing ~50% random bit errors on the first save.
            </p>
          </div>
          <div class="ed-card stone-1">
            <div class="card-eyebrow" style="color:var(--accent-sage);">What Real Security Needs</div>
            <div class="card-title">Survive sharing without spoiling the image</div>
            <p class="card-body">
              A leak-tracing tool must stay invisible to human eyes, survive messaging-app compression and resizing, and stay locked behind a secret passphrase.
            </p>
          </div>
        </div>
      </div>
      ${renderFooter(index, total)}`;
  },

  solution(slide, index, total) {
    const features = slide.features
      .map(
        (f, i) => `
        <div class="ed-card solution-item ${i === 0 ? "stone-1" : ""}">
          <div class="num-square ${i === 0 ? "dark" : "sage"}">0${i + 1}</div>
          <div>
            <div class="card-title" style="font-size:23px;margin-bottom:6px;">${f.title}</div>
            <p class="card-body" style="font-size:18.5px;">${f.body}</p>
          </div>
        </div>`
      )
      .join("");

    return `
      ${renderTopbar(slide.kicker)}
      ${renderHeading(slide)}
      <div class="solution-grid">
        <div class="ed-card" style="padding:30px 32px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <div>
              <div class="card-eyebrow" style="margin-bottom:4px;color:var(--accent-sage);">Visual Fidelity Check</div>
              <div class="card-title" style="margin-bottom:0;">Can you spot the watermark?</div>
            </div>
            <span class="ed-pill sage">41.6 dB · Looks Identical</span>
          </div>

          <div class="compare-pair">
            <div class="gallery-frame">
              <img src="assets/sample_slide.png" alt="Original confidential slide" />
              <div class="gallery-cap">
                <span>Original Image</span>
                <span style="font-family:var(--font-mono);font-size:13px;color:var(--text-muted);">Unprotected</span>
              </div>
            </div>
            <div class="gallery-frame">
              <img src="assets/watermarked_slide.png" alt="Bob's protected slide" />
              <div class="gallery-cap">
                <span>Bob's Protected Copy</span>
                <span style="font-family:var(--font-mono);font-size:13px;color:var(--accent-sage);">EMP-102 Hidden</span>
              </div>
            </div>
          </div>

          <div class="fidelity-footer">
            <span>Same sharp text, colors, and resolution — completely invisible to the eye.</span>
            <span style="font-family:var(--font-mono);font-size:14.5px;font-weight:700;color:var(--accent-sage);">SSIM 0.979</span>
          </div>
        </div>

        <div class="solution-right">${features}</div>
      </div>
      ${renderFooter(index, total)}`;
  },

  architecture(slide, index, total) {
    const tones = ["t1", "t2", "t3", "t4"];
    const legendCards = slide.modules
      .map(
        (m, i) => `
        <div class="tonal-tile ${tones[i]}">
          <div class="file-code">${m.file}</div>
          <h4>${m.name}</h4>
          <p>${m.desc}</p>
        </div>`
      )
      .join("");

    return `
      ${renderTopbar(slide.kicker)}
      ${renderHeading(slide)}
      <div class="arch-wrap">
        <div class="arch-diagram-box">
          ${renderArchitectureSvg()}
        </div>
        <div class="arch-stepped-strip">${legendCards}</div>
      </div>
      ${renderFooter(index, total)}`;
  },

  pipeline(slide, index, total) {
    const cols = slide.steps
      .map(
        (s, i) => `
        <div class="step-col ${i === 2 ? "highlight" : ""}">
          <div>
            <div class="step-big-num">${s.num}</div>
            <div class="card-title" style="font-size:25px;">${s.title}</div>
            <p class="card-body" style="font-size:19px;">${s.body}</p>
          </div>
          <div style="margin-top:22px;padding-top:16px;border-top:1px solid ${i === 2 ? "rgba(255,255,255,0.14)" : "var(--line-subtle)"};color:${i === 2 ? "#A6C0C2" : "var(--accent-sage)"};display:inline-flex;align-items:center;gap:10px;font-family:var(--font-mono);font-size:13.5px;font-weight:600;">
            ${iconSvg(s.icon, 20)}
            <span>STAGE ${s.num}</span>
          </div>
        </div>`
      )
      .join("");

    return `
      ${renderTopbar(slide.kicker)}
      ${renderHeading(slide)}
      <div class="pipeline-cols">${cols}</div>
      <div class="byte-strip-box">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="font-family:var(--font-mono);font-size:14px;color:var(--text-ink);font-weight:600;">
            COMPACT 32-BYTE WATERMARK PACKET (256 BITS · REPEATED 9× ACROSS IMAGE)
          </span>
          <span style="font-family:var(--font-mono);font-size:14px;color:var(--accent-sage);font-weight:600;">
            Self-heals up to 7 damaged bytes
          </span>
        </div>
        <div class="byte-track">
          <div class="byte-part p1">Tamper Seal · 6 B</div>
          <div class="byte-part p2">Encrypted Recipient ID + Copy # · 12 B</div>
          <div class="byte-part p3">Reed-Solomon Recovery Backup · 14 B</div>
        </div>
      </div>
      ${renderFooter(index, total)}`;
  },

  mechanism(slide, index, total) {
    const cardsHtml = slide.cards
      .map((c) => {
        const visual = c.image
          ? `<img src="${c.image}" alt="${c.title}" />`
          : renderGridSyncSvg();
        return `
          <div class="ed-card mech-card">
            <div class="mech-media">${visual}</div>
            <div>
              <div class="card-eyebrow" style="color:var(--accent-sage);">${c.eyebrow}</div>
              <div class="card-title" style="font-size:26px;">${c.title}</div>
              <p class="card-body" style="font-size:18.5px;">${c.body}</p>
            </div>
          </div>`;
      })
      .join("");

    return `
      ${renderTopbar(slide.kicker)}
      ${renderHeading(slide)}
      <div class="mech-grid">${cardsHtml}</div>
      ${renderFooter(index, total)}`;
  },

  demo(slide, index, total) {
    const rowsHtml = slide.steps
      .map(
        (s) => `
        <div class="demo-row">
          <div class="num-square dark">0${s.n}</div>
          <div>
            <div style="font-family:var(--font-display);font-size:21px;font-weight:700;color:var(--text-ink);margin-bottom:4px;">${s.title}</div>
            <div style="font-size:17.5px;color:var(--text-body);line-height:1.42;">${s.body}</div>
          </div>
        </div>`
      )
      .join("");

    return `
      ${renderTopbar(slide.kicker)}
      ${renderHeading(slide)}
      <div class="demo-grid">
        <div class="app-window">
          <div class="app-titlebar">
            <div class="win-dots"><i></i><i></i><i></i></div>
            <span>localhost:8501</span>
            <span>Live Web App</span>
          </div>
          <div class="app-nav">
            <div style="display:inline-flex;align-items:center;gap:10px;font-family:var(--font-display);font-weight:700;font-size:18px;">
              <span class="slide-brand-box" style="background:#F7F6F3;color:#141517;">ST</span>
              <span>StegoTrace</span>
            </div>
            <div style="display:inline-flex;gap:6px;background:#202226;padding:4px;border-radius:8px;font-size:14px;">
              <span style="padding:5px 14px;color:#A6A49F;">Protect</span>
              <span style="padding:5px 14px;border-radius:6px;background:#3F5A5C;color:#FFFFFF;font-weight:600;">Trace</span>
              <span style="padding:5px 14px;color:#A6A49F;">History</span>
            </div>
            <span style="padding:5px 14px;border-radius:6px;border:1px solid rgba(255,255,255,0.14);font-size:13.5px;color:#D6D3CD;">Settings</span>
          </div>
          <div class="app-canvas">
            <div style="display:flex;flex-direction:column;gap:12px;">
              <div style="font-family:var(--font-mono);font-size:12.5px;color:#A6A49F;text-transform:uppercase;letter-spacing:0.1em;">
                Uploaded Leaked Image (WhatsApp Compressed)
              </div>
              <img src="assets/whatsapp_leaked_slide.jpg" alt="Compressed slide" style="width:100%;aspect-ratio:16/10;object-fit:cover;border-radius:10px;border:1px solid rgba(255,255,255,0.12);" />
              <div style="font-family:var(--font-mono);font-size:13.5px;color:#A6A49F;">
                768 × 480 JPEG · Shrunk 25% &amp; Re-compressed
              </div>
            </div>

            <div style="background:#1C1E23;border:1px solid rgba(166,192,194,0.38);border-radius:14px;padding:28px;">
              <div style="font-family:var(--font-mono);font-size:13px;font-weight:700;color:#82B8B3;text-transform:uppercase;letter-spacing:0.1em;">
                ● Match Found
              </div>
              <div style="font-family:var(--font-display);font-size:38px;font-weight:700;margin-top:10px;color:#F7F6F3;letter-spacing:-0.025em;">
                Bob Vance
              </div>
              <div style="font-size:17px;color:#B9B7B1;margin-top:4px;">bob@company.com</div>
              <div style="margin-top:22px;padding-top:18px;border-top:1px solid rgba(255,255,255,0.1);display:grid;grid-template-columns:1fr 1fr;gap:14px;font-family:var(--font-mono);">
                <div>
                  <div style="font-size:11.5px;color:#8E8C86;text-transform:uppercase;">Recipient ID</div>
                  <div style="font-size:19px;font-weight:600;margin-top:4px;color:#F7F6F3;">EMP-102</div>
                </div>
                <div>
                  <div style="font-size:11.5px;color:#8E8C86;text-transform:uppercase;">Copy</div>
                  <div style="font-size:19px;font-weight:600;margin-top:4px;color:#F7F6F3;">#2</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="demo-checklist">${rowsHtml}</div>
      </div>
      ${renderFooter(index, total)}`;
  },

  benchmark(slide, index, total) {
    const tones = ["sage", "stone-2", "dark"];
    const statCards = slide.stats
      .map(
        (st, i) => `
        <div class="ed-card ${tones[i]}" style="justify-content:center;padding:24px 30px;">
          <div class="stat-figure">${st.value}</div>
          <div style="font-family:var(--font-display);font-size:20px;font-weight:700;margin-bottom:5px;">${st.label}</div>
          <div style="font-size:15.5px;opacity:0.84;line-height:1.4;">${st.sub}</div>
        </div>`
      )
      .join("");

    return `
      ${renderTopbar(slide.kicker)}
      ${renderHeading(slide)}
      <div class="bench-grid">
        <div class="ed-card chart-panel">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <div>
              <div class="card-eyebrow" style="margin-bottom:4px;">Measured Benchmark · Prototype Photo</div>
              <div class="card-title" style="font-size:24px;margin-bottom:0;">Bit Error Rate by Attack (Lower is Better)</div>
            </div>
            <span class="ed-pill rust">50% = Random Guessing</span>
          </div>
          <div class="chart-canvas-wrap">
            <canvas id="benchmark-chart" aria-label="StegoTrace vs Spatial LSB Benchmark Chart"></canvas>
          </div>
        </div>
        <div class="stat-stack">${statCards}</div>
      </div>
      ${renderFooter(index, total)}`;
  },

  limits(slide, index, total) {
    const resistedItems = slide.resisted
      .map(
        (t) =>
          `<li><span class="bullet-mark" style="background:var(--accent-sage);"></span><span>${t}</span></li>`
      )
      .join("");
    const futureItems = slide.future
      .map(
        (t) =>
          `<li><span class="bullet-mark" style="background:#A6C0C2;"></span><span>${t}</span></li>`
      )
      .join("");

    return `
      ${renderTopbar(slide.kicker)}
      ${renderHeading(slide)}
      <div class="limits-grid">
        <div class="ed-card stone-1" style="padding:40px 42px;">
          <span class="ed-pill sage" style="align-self:flex-start;margin-bottom:20px;">Works Reliably Today</span>
          <div class="card-title" style="font-size:32px;">Protected Against Everyday Leaks</div>
          <ul class="ed-list">${resistedItems}</ul>
        </div>

        <div class="ed-card dark" style="padding:40px 42px;">
          <span class="ed-pill on-dark" style="align-self:flex-start;margin-bottom:20px;">Known Limits &amp; Future Work</span>
          <div class="card-title" style="font-size:32px;">Next-Generation Upgrades</div>
          <ul class="ed-list">${futureItems}</ul>
        </div>
      </div>
      ${renderFooter(index, total)}`;
  },

  closing(slide, index, total) {
    const pills = slide.pills
      .map((p) => `<span class="ed-pill on-dark">${p}</span>`)
      .join("");

    return `
      ${renderTopbar(slide.kicker)}
      <div class="closing-stage">
        <h1 class="h-display" style="color:#F7F6F3;font-size:86px;">
          Invisible. <span style="color:#CFC8BE;">Resilient.</span> <span style="color:#8FB2B4;">Accountable.</span>
        </h1>
        <div class="closing-rule"></div>
        <p style="font-size:25px;line-height:1.5;color:#CFCBC4;max-width:940px;">${slide.subtitle}</p>
        <div class="closing-pills">${pills}</div>
        <div class="repo-pill-dark">
          ${iconSvg("github", 24)}
          <span>${DECK_META.repo}</span>
        </div>
        <p style="font-size:24px;color:#A6A49F;margin-top:12px;">Thank you — Any questions?</p>
      </div>
      ${renderFooter(index, total)}`;
  },
};

export function renderDeckSlides(slides, containerEl) {
  containerEl.innerHTML = "";
  const elements = [];

  slides.forEach((slide, idx) => {
    const section = document.createElement("section");
    section.className = `slide slide--${slide.layout}`;
    section.dataset.slideId = slide.id;
    section.setAttribute("aria-label", `${idx + 1}. ${slide.title}`);

    const renderer = LAYOUT_RENDERERS[slide.layout];
    if (!renderer) throw new Error(`Unknown slide layout: ${slide.layout}`);

    section.innerHTML = renderer(slide, idx, slides.length);
    containerEl.appendChild(section);
    elements.push(section);
  });

  return elements;
}
