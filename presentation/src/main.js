import { SLIDES } from "./data/slides.js";
import { DeckController } from "./engine/DeckController.js";
import { ViewportScaler } from "./engine/ViewportScaler.js";
import { renderDeckSlides } from "./renderers/SlideRenderer.js";
import { mountBenchmarkChart } from "./visuals/Charts.js";
import { iconSvg } from "./visuals/Icons.js";
import { WebGLWaveField } from "./visuals/WebGLWaveField.js";

function bootstrap() {
  const params = new URLSearchParams(window.location.search);
  const isPrintMode = params.get("print") === "1";
  if (isPrintMode) {
    document.body.classList.add("print-mode");
  }

  const stageEl = document.getElementById("stage");
  const deckEl = document.getElementById("deck");
  const progressFillEl = document.getElementById("progress-fill");
  const counterEl = document.getElementById("hud-counter");
  const notesDrawerEl = document.getElementById("notes-drawer");
  const notesTextEl = document.getElementById("notes-text");
  const overviewEl = document.getElementById("overview-modal");
  const overviewGridEl = document.getElementById("overview-grid");
  const webglCanvas = document.getElementById("webgl-bg");

  const slideEls = renderDeckSlides(SLIDES, deckEl);
  const chartCanvas = document.getElementById("benchmark-chart");
  const benchmarkChart = mountBenchmarkChart(chartCanvas, { isPrintMode });

  if (isPrintMode) {
    window.__DECK_READY__ = true;
    return;
  }

  const scaler = new ViewportScaler(stageEl, { width: 1920, height: 1080 });
  scaler.mount();

  const waveField = new WebGLWaveField(webglCanvas);
  waveField.start();

  const pad = (n) => String(n).padStart(2, "0");
  overviewGridEl.innerHTML = SLIDES.map(
    (s, i) => `
      <button class="overview-tile" data-index="${i}">
        <div class="overview-num">${pad(i + 1)} · ${s.kicker}</div>
        <div class="overview-title">${s.title}</div>
        <div class="overview-sub">${s.subtitle}</div>
      </button>`
  ).join("");

  const controller = new DeckController({
    slides: SLIDES,
    slideEls,
    progressFillEl,
    counterEl,
    notesDrawerEl,
    notesTextEl,
    overviewEl,
    onSlideChange: (_idx, slide) => {
      waveField.setDarkMode(slide.layout === "closing");
      if (slide.layout === "benchmark" && benchmarkChart) {
        benchmarkChart.reset();
        benchmarkChart.update();
      }
    },
  });
  controller.mount();

  overviewGridEl.querySelectorAll(".overview-tile").forEach((btn) => {
    btn.addEventListener("click", () => {
      controller.goTo(Number(btn.dataset.index));
      controller.toggleOverview(false);
    });
  });

  const btnPrev = document.getElementById("btn-prev");
  const btnNext = document.getElementById("btn-next");
  const btnOverview = document.getElementById("btn-overview");
  const btnNotes = document.getElementById("btn-notes");
  const btnFs = document.getElementById("btn-fs");
  const btnCloseOverview = document.getElementById("btn-close-overview");

  btnPrev.innerHTML = iconSvg("chevronLeft", 16);
  btnNext.innerHTML = iconSvg("chevronRight", 16);
  btnOverview.innerHTML = `${iconSvg("grid", 14)}<span>Slides</span>`;
  btnNotes.innerHTML = `${iconSvg("notes", 14)}<span>Notes</span>`;
  btnFs.innerHTML = iconSvg("expand", 14);

  btnPrev.addEventListener("click", () => controller.prev());
  btnNext.addEventListener("click", () => controller.next());
  btnOverview.addEventListener("click", () => controller.toggleOverview());
  btnNotes.addEventListener("click", () => controller.toggleNotes());
  btnFs.addEventListener("click", () => controller.toggleFullscreen());
  btnCloseOverview.addEventListener("click", () => controller.toggleOverview(false));

  window.__DECK_READY__ = true;
}

document.addEventListener("DOMContentLoaded", bootstrap);
