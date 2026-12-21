/**
 * ViewportScaler — Keeps the 1920x1080 presentation stage crisp and centered
 * across any viewport ratio without clipping or scrollbars.
 */
export class ViewportScaler {
  constructor(stageEl, { width = 1920, height = 1080 } = {}) {
    this.stageEl = stageEl;
    this.stageWidth = width;
    this.stageHeight = height;
    this._onResize = () => this.update();
  }

  mount() {
    this.update();
    window.addEventListener("resize", this._onResize, { passive: true });
    document.addEventListener("fullscreenchange", this._onResize);
  }

  unmount() {
    window.removeEventListener("resize", this._onResize);
    document.removeEventListener("fullscreenchange", this._onResize);
  }

  update() {
    if (document.body.classList.contains("print-mode")) {
      this.stageEl.style.transform = "none";
      return;
    }
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const scale = Math.min(vw / this.stageWidth, vh / this.stageHeight);
    this.stageEl.style.transform = `scale(${scale.toFixed(5)})`;
  }
}
