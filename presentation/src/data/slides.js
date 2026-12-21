/**
 * Single Source of Truth for StegoTrace Presentation Data.
 * Keeps copy approachable, jargon-free, and strictly decoupled from layout rendering.
 */

export const DECK_META = {
  brand: "StegoTrace",
  course: "Information Security — Semester Project",
  author: "Muhammad Tabish",
  repo: "github.com/MuhammadTabish0/StegoTrace",
};

export const BENCHMARK_DATA = {
  // Real measured Bit Error Rates (%) from results/benchmark_results.csv (Prototype Photo, strength=28)
  labels: [
    "PNG (Clean)",
    "JPEG Q90",
    "JPEG Q75",
    "JPEG Q50",
    "Resize 75%",
    "Resize 50%",
    "Noise",
    "Screenshot",
    "WhatsApp",
  ],
  stegoTraceBer: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
  lsbBer: [0.0, 47.66, 56.64, 49.22, 54.3, 49.61, 52.73, 49.61, 44.53],
};

export const SLIDES = [
  {
    id: "cover",
    layout: "hero",
    kicker: "Information Security Project",
    title: "StegoTrace",
    subtitle:
      "Invisible watermarks that trace leaked images back to the exact person — even after WhatsApp compression and resizing.",
    notes:
      "Welcome everyone. Today I'm presenting StegoTrace — a practical security tool that embeds invisible recipient IDs into confidential images so if one leaks on WhatsApp or social media, we can still identify who shared it.",
  },
  {
    id: "problem",
    layout: "problem",
    kicker: "01 · The Problem",
    title: "When a private image leaks, normal watermarks disappear.",
    subtitle:
      "Companies share sensitive slides, blueprints, and photos with multiple people. As soon as a copy goes through WhatsApp or JPEG compression, traditional pixel hiding breaks.",
    notes:
      "Start with the real-world story: sharing one confidential slide with Alice, Bob, and Clara. Traditional LSB steganography hides data in tiny pixel bits, so a single JPEG save wipes it out with ~50% random errors.",
  },
  {
    id: "solution",
    layout: "solution",
    kicker: "02 · Our Solution",
    title: "One unique, invisible fingerprint for every recipient.",
    subtitle:
      "StegoTrace creates a separate watermarked copy for each person that looks identical to the eye but carries their locked identity inside.",
    features: [
      {
        icon: "shield",
        tone: "emerald",
        title: "Survives real-world sharing",
        body: "Still recovers the ID after JPEG compression, WhatsApp re-encoding, resizing, noise, and full-screen screenshots.",
      },
      {
        icon: "scan",
        tone: "cyan",
        title: "No original image required",
        body: "Just upload the leaked copy on its own — StegoTrace extracts and verifies the hidden ID automatically.",
      },
      {
        icon: "lock",
        tone: "indigo",
        title: "Locked with a secret passphrase",
        body: "Encrypted and signed so nobody without the secret key can read, remove, or fake another employee's ID.",
      },
    ],
    notes:
      "Notice the side-by-side slide comparison on the left: to human eyes they are identical (41.6 dB quality), yet each copy carries a completely different encrypted ID.",
  },
  {
    id: "architecture",
    layout: "architecture",
    kicker: "03 · System Architecture",
    title: "Four clean layers from upload to leak trace.",
    subtitle:
      "Each layer has one clear job: a simple web workspace on top, security and backup coding in the middle, frequency-domain image hiding underneath, and a local custody database.",
    modules: [
      {
        file: "app.py",
        name: "Web Workspace",
        desc: "Minimal 3-view app (Protect, Trace, History) with zero clutter.",
      },
      {
        file: "crypto_payload.py + reed_solomon.py",
        name: "Security & Recovery",
        desc: "Locks the ID with AES + tamper seal, then adds error-recovery backup.",
      },
      {
        file: "dwt_dct.py",
        name: "Pattern Engine",
        desc: "Hides the 256-bit signal across brightness frequency patterns on a fixed grid.",
      },
      {
        file: "registry.py",
        name: "Custody Database",
        desc: "SQLite database linking each copy number to the recipient and trace log.",
      },
    ],
    notes:
      "Walk left to right across the top Protect path and back along the bottom Trace path. Highlight that the architecture is modular and cleanly separated in Python.",
  },
  {
    id: "pipeline",
    layout: "pipeline",
    kicker: "04 · How It Works",
    title: "Four simple steps behind every protected copy.",
    subtitle:
      "Before touching a single pixel, we lock the recipient ID, protect it against damage, and spread it across the whole image.",
    steps: [
      {
        num: "01",
        icon: "lock",
        tone: "indigo",
        title: "Lock the ID",
        body: "Encrypt the recipient's ID with a secret passphrase and attach a 48-bit tamper seal.",
      },
      {
        num: "02",
        icon: "layers",
        tone: "cyan",
        title: "Add Error Backup",
        body: "Reed-Solomon backup data repairs up to 7 damaged bytes automatically before unlocking.",
      },
      {
        num: "03",
        icon: "waves",
        tone: "emerald",
        title: "Hide in Patterns",
        body: "Spread all 256 bits 9 times across brightness frequency blocks using a secret shuffle.",
      },
      {
        num: "04",
        icon: "database",
        tone: "indigo",
        title: "Save Custody Record",
        body: "Record who received which copy so tracing a leaked file immediately shows their details.",
      },
    ],
    notes:
      "Point to the 32-byte payload bar at the bottom: 6 bytes tamper seal + 12 bytes encrypted ID + 14 bytes error-recovery backup = only 32 bytes total, which makes it super durable.",
  },
  {
    id: "mechanism",
    layout: "mechanism",
    kicker: "05 · Why It Survives",
    title: "Engineered for what actually happens during a leak.",
    subtitle:
      "Three practical design choices let StegoTrace survive compression, scaling, and screenshots where traditional LSB fails.",
    cards: [
      {
        eyebrow: "01 · Brightness Only",
        title: "Hides in light, not color",
        body: "JPEG and WhatsApp aggressively compress color channels, but preserve brightness. Here is the amplified (25x) invisible perturbation.",
        image: "assets/residual_heatmap.png",
      },
      {
        eyebrow: "02 · Wavelet + DCT Patterns",
        title: "Lives in the main structure",
        body: "A 2D Haar wavelet splits the image into 4 bands. We embed inside the top-left core band (LL1) that compression must keep.",
        image: "assets/dwt_subbands.png",
      },
      {
        eyebrow: "03 · Standard 768×768 Grid",
        title: "Re-aligns after resizing",
        body: "Both hiding and checking map onto a fixed grid, so half-size downloads or full-screen screenshots snap right back into place.",
        diagram: "gridSync",
      },
    ],
    notes:
      "These first two images are real outputs generated directly by our StegoTrace Python engine — the 25x amplified diff heatmap and the 2D Haar wavelet subbands.",
  },
  {
    id: "demo",
    layout: "demo",
    kicker: "06 · Live Demo",
    title: "Simple workflow — ready to demo in 30 seconds.",
    subtitle:
      "A clean, distraction-free web workspace where anyone can protect files and trace leaks without touching technical settings.",
    steps: [
      {
        n: "1",
        title: "Protect & Share",
        body: "Upload an image, enter Alice, Bob, and Clara, and download 3 unique copies.",
      },
      {
        n: "2",
        title: "Simulate a WhatsApp Leak",
        body: "Shrink and compress Bob's copy just like messaging apps do.",
      },
      {
        n: "3",
        title: "Trace the Source",
        body: "Upload the compressed file — StegoTrace instantly flags Bob Vance (EMP-102).",
      },
      {
        n: "4",
        title: "Wrong Passphrase Check",
        body: "Change the secret passphrase in Settings — tracing immediately returns No Match.",
      },
    ],
    notes:
      "Switch to the live Streamlit app at http://localhost:8501 here to walk through these 4 steps live. If projector/browser switches are tricky, this slide already shows a real compressed output trace.",
  },
  {
    id: "benchmark",
    layout: "benchmark",
    kicker: "07 · Test Results",
    title: "Tested across 14 real-world image attacks.",
    subtitle:
      "Both StegoTrace and traditional LSB hid the exact same encrypted ID, then faced JPEG compression, resizing, noise, screenshots, and WhatsApp pipelines.",
    stats: [
      {
        value: "98%",
        tone: "emerald",
        label: "Overall Survival Rate",
        sub: "41 / 42 attacks passed across photos, blueprints & slides (vs. 12% for LSB)",
      },
      {
        value: "42.8 dB",
        tone: "cyan",
        label: "Image Fidelity (PSNR)",
        sub: "SSIM 0.974 — visually indistinguishable from the original file",
      },
      {
        value: "0.00%",
        tone: "indigo",
        label: "Error Under WhatsApp & Q50",
        sub: "Traditional LSB jumps to ~48–54% random error on the very first JPEG save",
      },
    ],
    notes:
      "Point at the red bars shooting straight to 50% on JPEG Q90 — 50% bit error means pure random guessing. Meanwhile StegoTrace stays flat at 0% error across compression, half-size scaling, noise, and WhatsApp.",
  },
  {
    id: "limits",
    layout: "limits",
    kicker: "08 · Scope & Future Work",
    title: "Strong today — honest about the boundaries.",
    subtitle:
      "Good security engineering means clearly stating both what the system defends against and where next-generation improvements belong.",
    resisted: [
      "JPEG compression down to Q40–Q50 and repeated PNG/JPEG conversions",
      "WhatsApp, Slack, and web downscaling (50% to 125% resolution)",
      "Full-frame OS screenshots, brightness/contrast shifts, mild noise and blur",
      "Unauthorized extraction, wrong secret keys, and employee ID forgery",
    ],
    future: [
      "Heavy cropping or angled phone-camera screen photos → add AI/neural sync watermarking",
      "Multi-page confidential PDFs → extend pipeline to watermark every page automatically",
      "Multi-user collusion (averaging two copies) → pair with anti-collusion fingerprinting codes",
    ],
    notes:
      "Professors really appreciate an honest threat model. Emphasize that digital leaks and full-frame screenshots are rock-solid today, while heavy asymmetric crops and phone photos are clear future-work directions.",
  },
  {
    id: "closing",
    layout: "closing",
    kicker: "09 · Conclusion",
    title: "Invisible. Resilient. Accountable.",
    subtitle:
      "StegoTrace brings encryption, error recovery, and frequency-domain watermarking together in a practical, open-source leak-tracing tool.",
    pills: [
      "Encrypted & Tamper-Proof",
      "Survives Real-World Compression",
      "12 Automated Tests + CI Passing",
    ],
    notes:
      "Summarize the three pillars, share the GitHub link, and open the floor for questions!",
  },
];
