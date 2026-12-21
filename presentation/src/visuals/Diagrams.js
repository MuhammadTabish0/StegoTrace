/**
 * Architectural Editorial SVG Diagrams (Light Gallery Canvas + Warm Stone + Slate-Sage + Terracotta).
 */

export function renderProblemFlowSvg() {
  return `
  <svg viewBox="0 0 1620 296" width="100%" height="100%" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="How private images leak and break traditional watermarks">
    <defs>
      <marker id="arrInk" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto">
        <path d="M0 1 L9 5 L0 9 Z" fill="#141517"/>
      </marker>
      <marker id="arrRust" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto">
        <path d="M0 1 L9 5 L0 9 Z" fill="#B5493A"/>
      </marker>
    </defs>

    <!-- Step 1: Private File (Light Stone) -->
    <rect x="16" y="48" width="300" height="200" rx="14" fill="#F0EDE8" stroke="rgba(20,21,23,0.12)" stroke-width="1.2"/>
    <rect x="44" y="74" width="40" height="30" rx="5" fill="#141517"/>
    <text x="64" y="94" text-anchor="middle" fill="#FFFFFF" font-family="JetBrains Mono, monospace" font-size="13" font-weight="700">01</text>
    <text x="98" y="94" fill="#767570" font-family="JetBrains Mono, monospace" font-size="13" font-weight="600" letter-spacing="1.2">ORIGINAL</text>
    <text x="44" y="144" fill="#141517" font-family="Space Grotesk, Inter, sans-serif" font-size="27" font-weight="700">Private Image</text>
    <text x="44" y="180" fill="#3E4046" font-family="Inter, sans-serif" font-size="18">Slides, chip blueprints,</text>
    <text x="44" y="206" fill="#3E4046" font-family="Inter, sans-serif" font-size="18">or prototype photos</text>

    <!-- Connector 1 -> 2 -->
    <path d="M316 148 L406 148" stroke="#141517" stroke-width="2" class="anim-dash" marker-end="url(#arrInk)"/>

    <!-- Step 2: Shared With Team (Warm Greige) -->
    <rect x="416" y="28" width="318" height="240" rx="14" fill="#E3DDD5" stroke="rgba(20,21,23,0.12)" stroke-width="1.2"/>
    <text x="444" y="66" fill="#3E4046" font-family="JetBrains Mono, monospace" font-size="13" font-weight="600" letter-spacing="1.2">02 · SHARED WITH TEAM</text>

    <rect x="444" y="86" width="262" height="44" rx="8" fill="#FFFFFF" stroke="rgba(20,21,23,0.08)"/>
    <circle cx="468" cy="108" r="5" fill="#3F5A5C"/>
    <text x="486" y="114" fill="#141517" font-family="Inter, sans-serif" font-size="17" font-weight="500">Alice · Finance</text>

    <rect x="444" y="140" width="262" height="44" rx="8" fill="#FAECEA" stroke="rgba(181,73,58,0.45)" stroke-width="1.4"/>
    <circle cx="468" cy="162" r="5" fill="#B5493A"/>
    <text x="486" y="168" fill="#141517" font-family="Inter, sans-serif" font-size="17" font-weight="700">Bob · Hardware</text>

    <rect x="444" y="194" width="262" height="44" rx="8" fill="#FFFFFF" stroke="rgba(20,21,23,0.08)"/>
    <circle cx="468" cy="216" r="5" fill="#767570"/>
    <text x="486" y="222" fill="#141517" font-family="Inter, sans-serif" font-size="17" font-weight="500">Clara · Legal</text>

    <!-- Connector 2 -> 3 -->
    <path d="M734 162 L830 162" stroke="#B5493A" stroke-width="2.2" class="anim-dash" marker-end="url(#arrRust)"/>

    <!-- Step 3: Leaked on WhatsApp / JPEG -->
    <rect x="840" y="48" width="326" height="200" rx="14" fill="#FFFFFF" stroke="rgba(181,73,58,0.42)" stroke-width="1.6"/>
    <rect x="868" y="74" width="40" height="30" rx="5" fill="#B5493A"/>
    <text x="888" y="94" text-anchor="middle" fill="#FFFFFF" font-family="JetBrains Mono, monospace" font-size="13" font-weight="700">03</text>
    <text x="922" y="94" fill="#B5493A" font-family="JetBrains Mono, monospace" font-size="13" font-weight="600" letter-spacing="1.2">LEAK CHANNEL</text>
    <text x="868" y="144" fill="#141517" font-family="Space Grotesk, Inter, sans-serif" font-size="27" font-weight="700">WhatsApp / Social</text>
    <text x="868" y="180" fill="#3E4046" font-family="Inter, sans-serif" font-size="18">Auto-compressed to JPEG,</text>
    <text x="868" y="206" fill="#3E4046" font-family="Inter, sans-serif" font-size="18">shrunk &amp; re-saved</text>

    <!-- Connector 3 -> 4 -->
    <path d="M1166 148 L1264 148" stroke="#B5493A" stroke-width="2.2" class="anim-dash" marker-end="url(#arrRust)"/>

    <!-- Step 4: Traditional Failure (Dark Ink Anchor + Terracotta Alert) -->
    <rect x="1274" y="48" width="330" height="200" rx="14" fill="#141517"/>
    <rect x="1302" y="74" width="174" height="28" rx="14" fill="rgba(181,73,58,0.28)" stroke="rgba(227,118,102,0.5)"/>
    <text x="1320" y="93" fill="#F29F92" font-family="JetBrains Mono, monospace" font-size="12.5" font-weight="600" letter-spacing="1.1">NORMAL LSB FAILS</text>
    <text x="1302" y="144" fill="#F7F6F3" font-family="Space Grotesk, Inter, sans-serif" font-size="27" font-weight="700">Watermark Wiped</text>
    <text x="1302" y="180" fill="#CFCBC4" font-family="Inter, sans-serif" font-size="18">Pixel bits shatter on the</text>
    <text x="1302" y="206" fill="#CFCBC4" font-family="Inter, sans-serif" font-size="18">very first JPEG save.</text>
  </svg>`;
}

export function renderArchitectureSvg() {
  return `
  <svg viewBox="0 0 1680 432" width="100%" height="100%" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="StegoTrace 4-layer system architecture">
    <defs>
      <marker id="arrArchFwd" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto">
        <path d="M0 1 L9 5 L0 9 Z" fill="#141517"/>
      </marker>
      <marker id="arrArchBack" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto">
        <path d="M0 1 L9 5 L0 9 Z" fill="#3F5A5C"/>
      </marker>
    </defs>

    <!-- Directional Track Pills -->
    <rect x="18" y="14" width="290" height="34" rx="17" fill="#141517"/>
    <text x="40" y="36" fill="#F7F6F3" font-family="JetBrains Mono, monospace" font-size="13.5" font-weight="600">PROTECT FLOW (EMBED)  →</text>

    <rect x="1352" y="384" width="310" height="34" rx="17" fill="#3F5A5C"/>
    <text x="1376" y="406" fill="#FFFFFF" font-family="JetBrains Mono, monospace" font-size="13.5" font-weight="600">←  TRACE FLOW (VERIFY)</text>

    <!-- Layer 1: Light Stone -->
    <rect x="18" y="78" width="342" height="276" rx="16" fill="#F0EDE8" stroke="rgba(20,21,23,0.12)" stroke-width="1.2"/>
    <text x="48" y="116" fill="#767570" font-family="JetBrains Mono, monospace" font-size="13" font-weight="600" letter-spacing="1.2">LAYER 01 · INTERFACE</text>
    <text x="48" y="156" fill="#141517" font-family="Space Grotesk, Inter, sans-serif" font-size="28" font-weight="700">Web Workspace</text>
    <rect x="48" y="182" width="282" height="42" rx="8" fill="#FFFFFF" stroke="rgba(20,21,23,0.08)"/>
    <text x="66" y="209" fill="#141517" font-family="Inter, sans-serif" font-size="16.5" font-weight="500">Protect · Create Unique Copies</text>
    <rect x="48" y="234" width="282" height="42" rx="8" fill="#FFFFFF" stroke="rgba(20,21,23,0.08)"/>
    <text x="66" y="261" fill="#141517" font-family="Inter, sans-serif" font-size="16.5" font-weight="500">Trace · Upload Leaked File</text>
    <rect x="48" y="286" width="282" height="42" rx="8" fill="#FFFFFF" stroke="rgba(20,21,23,0.08)"/>
    <text x="66" y="313" fill="#141517" font-family="Inter, sans-serif" font-size="16.5" font-weight="500">History · Shared &amp; Checked</text>

    <!-- Layer 2: Medium Stone -->
    <rect x="452" y="78" width="342" height="276" rx="16" fill="#E3DDD5" stroke="rgba(20,21,23,0.12)" stroke-width="1.2"/>
    <text x="482" y="116" fill="#5A5854" font-family="JetBrains Mono, monospace" font-size="13" font-weight="600" letter-spacing="1.2">LAYER 02 · SECURITY</text>
    <text x="482" y="156" fill="#141517" font-family="Space Grotesk, Inter, sans-serif" font-size="28" font-weight="700">Lock &amp; Backup</text>
    <rect x="482" y="182" width="282" height="42" rx="8" fill="rgba(255,255,255,0.78)" stroke="rgba(20,21,23,0.08)"/>
    <text x="500" y="209" fill="#141517" font-family="Inter, sans-serif" font-size="16.5" font-weight="500">Passphrase Key Derivation</text>
    <rect x="482" y="234" width="282" height="42" rx="8" fill="rgba(255,255,255,0.78)" stroke="rgba(20,21,23,0.08)"/>
    <text x="500" y="261" fill="#141517" font-family="Inter, sans-serif" font-size="16.5" font-weight="500">AES Encryption + 48-bit Seal</text>
    <rect x="482" y="286" width="282" height="42" rx="8" fill="rgba(255,255,255,0.78)" stroke="rgba(20,21,23,0.08)"/>
    <text x="500" y="313" fill="#141517" font-family="Inter, sans-serif" font-size="16.5" font-weight="500">Reed-Solomon Error Backup</text>

    <!-- Layer 3: Deep Charcoal (Canva Bold Contrast) -->
    <rect x="886" y="78" width="342" height="276" rx="16" fill="#23252A"/>
    <text x="916" y="116" fill="#A6A49F" font-family="JetBrains Mono, monospace" font-size="13" font-weight="600" letter-spacing="1.2">LAYER 03 · IMAGE ENGINE</text>
    <text x="916" y="156" fill="#F7F6F3" font-family="Space Grotesk, Inter, sans-serif" font-size="28" font-weight="700">Pattern Engine</text>
    <rect x="916" y="182" width="282" height="42" rx="8" fill="rgba(255,255,255,0.08)" stroke="rgba(255,255,255,0.10)"/>
    <text x="934" y="209" fill="#F0EDE8" font-family="Inter, sans-serif" font-size="16.5">Brightness Only (No Color)</text>
    <rect x="916" y="234" width="282" height="42" rx="8" fill="rgba(255,255,255,0.08)" stroke="rgba(255,255,255,0.10)"/>
    <text x="934" y="261" fill="#F0EDE8" font-family="Inter, sans-serif" font-size="16.5">768×768 Auto-Align Grid</text>
    <rect x="916" y="286" width="282" height="42" rx="8" fill="rgba(255,255,255,0.08)" stroke="rgba(255,255,255,0.10)"/>
    <text x="934" y="313" fill="#F0EDE8" font-family="Inter, sans-serif" font-size="16.5">Haar Wavelet + DCT (9× Copy)</text>

    <!-- Layer 4: Signature Slate-Sage (Pin 1 Accent Column!) -->
    <rect x="1320" y="78" width="342" height="276" rx="16" fill="#3F5A5C"/>
    <text x="1350" y="116" fill="#C4D8D9" font-family="JetBrains Mono, monospace" font-size="13" font-weight="600" letter-spacing="1.2">LAYER 04 · STORAGE</text>
    <text x="1350" y="156" fill="#FFFFFF" font-family="Space Grotesk, Inter, sans-serif" font-size="28" font-weight="700">Custody Database</text>
    <rect x="1350" y="182" width="282" height="42" rx="8" fill="rgba(255,255,255,0.12)" stroke="rgba(255,255,255,0.16)"/>
    <text x="1368" y="209" fill="#FFFFFF" font-family="Inter, sans-serif" font-size="16.5">Local SQLite Registry</text>
    <rect x="1350" y="234" width="282" height="42" rx="8" fill="rgba(255,255,255,0.12)" stroke="rgba(255,255,255,0.16)"/>
    <text x="1368" y="261" fill="#FFFFFF" font-family="Inter, sans-serif" font-size="16.5">Copy # → Name &amp; Email</text>
    <rect x="1350" y="286" width="282" height="42" rx="8" fill="rgba(255,255,255,0.12)" stroke="rgba(255,255,255,0.16)"/>
    <text x="1368" y="313" fill="#FFFFFF" font-family="Inter, sans-serif" font-size="16.5">Leak Investigation Log</text>

    <!-- Forward Protect Arrows -->
    <path d="M360 172 L442 172" stroke="#141517" stroke-width="2.4" class="anim-dash" marker-end="url(#arrArchFwd)"/>
    <path d="M794 172 L876 172" stroke="#141517" stroke-width="2.4" class="anim-dash" marker-end="url(#arrArchFwd)"/>
    <path d="M1228 172 L1310 172" stroke="#141517" stroke-width="2.4" class="anim-dash" marker-end="url(#arrArchFwd)"/>

    <!-- Return Trace Arrows -->
    <path d="M1320 264 L1238 264" stroke="#3F5A5C" stroke-width="2.4" class="anim-dash" marker-end="url(#arrArchBack)"/>
    <path d="M886 264 L804 264" stroke="#3F5A5C" stroke-width="2.4" class="anim-dash" marker-end="url(#arrArchBack)"/>
    <path d="M452 264 L370 264" stroke="#3F5A5C" stroke-width="2.4" class="anim-dash" marker-end="url(#arrArchBack)"/>
  </svg>`;
}

export function renderGridSyncSvg() {
  return `
  <svg viewBox="0 0 460 270" width="100%" height="100%" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Canonical 768x768 grid alignment">
    <defs>
      <marker id="arrGrid" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
        <path d="M0 1 L9 5 L0 9 Z" fill="#3F5A5C"/>
      </marker>
    </defs>

    <!-- Original size -->
    <rect x="18" y="28" width="132" height="84" rx="10" fill="#FFFFFF" stroke="rgba(20,21,23,0.22)" stroke-width="1.4"/>
    <text x="34" y="64" fill="#141517" font-family="Space Grotesk, Inter, sans-serif" font-size="15" font-weight="700">Original</text>
    <text x="34" y="88" fill="#767570" font-family="JetBrains Mono, monospace" font-size="13">1024 × 640</text>

    <!-- Resized leak -->
    <rect x="34" y="156" width="116" height="72" rx="10" fill="#FAECEA" stroke="rgba(181,73,58,0.45)" stroke-width="1.4"/>
    <text x="48" y="188" fill="#141517" font-family="Space Grotesk, Inter, sans-serif" font-size="15" font-weight="700">Resized</text>
    <text x="48" y="210" fill="#B5493A" font-family="JetBrains Mono, monospace" font-size="13">512 × 320</text>

    <!-- Converging arrows -->
    <path d="M150 70 C192 70, 200 116, 236 124" stroke="#3F5A5C" stroke-width="2" class="anim-dash" marker-end="url(#arrGrid)"/>
    <path d="M150 192 C192 192, 200 150, 236 144" stroke="#3F5A5C" stroke-width="2" class="anim-dash" marker-end="url(#arrGrid)"/>

    <!-- Aligned Standard Grid -->
    <rect x="248" y="32" width="192" height="204" rx="12" fill="#3F5A5C"/>
    <line x1="296" y1="68" x2="296" y2="190" stroke="rgba(255,255,255,0.25)"/>
    <line x1="344" y1="68" x2="344" y2="190" stroke="rgba(255,255,255,0.25)"/>
    <line x1="392" y1="68" x2="392" y2="190" stroke="rgba(255,255,255,0.25)"/>
    <line x1="264" y1="99" x2="424" y2="99" stroke="rgba(255,255,255,0.25)"/>
    <line x1="264" y1="130" x2="424" y2="130" stroke="rgba(255,255,255,0.25)"/>
    <line x1="264" y1="160" x2="424" y2="160" stroke="rgba(255,255,255,0.25)"/>
    <rect x="298" y="101" width="44" height="27" rx="3" fill="rgba(255,255,255,0.28)"/>
    <rect x="346" y="132" width="44" height="26" rx="3" fill="#F0EDE8"/>
    <text x="274" y="56" fill="#E6EFEF" font-family="JetBrains Mono, monospace" font-size="13" font-weight="600">768 × 768 GRID</text>
    <text x="274" y="218" fill="#FFFFFF" font-family="Inter, sans-serif" font-size="14" font-weight="600">Blocks align blindly</text>
  </svg>`;
}
