/**
 * DeckController — Manages single-slide navigation via scroll hijacking,
 * keyboard shortcuts, touch swipe, URL hash sync, overview grid, and speaker notes.
 */
export class DeckController {
  constructor({ slides, slideEls, progressFillEl, counterEl, notesDrawerEl, notesTextEl, overviewEl, onSlideChange }) {
    this.slides = slides;
    this.slideEls = slideEls;
    this.progressFillEl = progressFillEl;
    this.counterEl = counterEl;
    this.notesDrawerEl = notesDrawerEl;
    this.notesTextEl = notesTextEl;
    this.overviewEl = overviewEl;
    this.onSlideChange = onSlideChange;

    this.current = this._initialIndexFromHash();
    this._wheelLockedUntil = 0;
    this._wheelAccum = 0;
    this._touchStartY = null;
    this._touchStartX = null;
    this._overviewOpen = false;
    this._notesOpen = false;
  }

  mount() {
    this._bindEvents();
    this.goTo(this.current, { updateHash: false });
  }

  _initialIndexFromHash() {
    const match = window.location.hash.match(/^#slide-(\d+)$/);
    if (!match) return 0;
    const idx = parseInt(match[1], 10) - 1;
    return Number.isNaN(idx) ? 0 : Math.max(0, Math.min(this.slides.length - 1, idx));
  }

  goTo(index, { updateHash = true } = {}) {
    const clamped = Math.max(0, Math.min(this.slides.length - 1, index));
    this.current = clamped;

    this.slideEls.forEach((el, i) => {
      el.classList.toggle("is-active", i === clamped);
      el.classList.toggle("is-prev", i < clamped);
      el.setAttribute("aria-hidden", i === clamped ? "false" : "true");
    });

    const pct = ((clamped + 1) / this.slides.length) * 100;
    if (this.progressFillEl) this.progressFillEl.style.width = `${pct}%`;

    const pad = (n) => String(n).padStart(2, "0");
    if (this.counterEl) {
      this.counterEl.textContent = `${pad(clamped + 1)} / ${pad(this.slides.length)}`;
    }

    if (this.notesTextEl) {
      this.notesTextEl.textContent = this.slides[clamped]?.notes || "";
    }

    this._syncOverviewHighlight();

    if (updateHash) {
      history.replaceState(null, "", `#slide-${clamped + 1}`);
    }

    if (typeof this.onSlideChange === "function") {
      this.onSlideChange(clamped, this.slides[clamped]);
    }
  }

  next() {
    if (this.current < this.slides.length - 1) this.goTo(this.current + 1);
  }

  prev() {
    if (this.current > 0) this.goTo(this.current - 1);
  }

  toggleNotes(force) {
    this._notesOpen = typeof force === "boolean" ? force : !this._notesOpen;
    this.notesDrawerEl?.classList.toggle("is-open", this._notesOpen);
  }

  toggleOverview(force) {
    this._overviewOpen = typeof force === "boolean" ? force : !this._overviewOpen;
    this.overviewEl?.classList.toggle("is-open", this._overviewOpen);
  }

  toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.().catch(() => {});
    } else {
      document.exitFullscreen?.().catch(() => {});
    }
  }

  _syncOverviewHighlight() {
    if (!this.overviewEl) return;
    this.overviewEl.querySelectorAll(".overview-tile").forEach((tile, i) => {
      tile.classList.toggle("is-current", i === this.current);
    });
  }

  _bindEvents() {
    // Scroll hijacking with inertia cooldown so trackpads step cleanly one slide at a time
    window.addEventListener(
      "wheel",
      (e) => {
        if (document.body.classList.contains("print-mode") || this._overviewOpen) return;
        e.preventDefault();
        const now = performance.now();
        if (now < this._wheelLockedUntil) return;

        const delta = Math.abs(e.deltaY) >= Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
        this._wheelAccum += delta;
        if (Math.abs(this._wheelAccum) < 38) return;

        if (this._wheelAccum > 0) this.next();
        else this.prev();

        this._wheelAccum = 0;
        this._wheelLockedUntil = now + 520;
      },
      { passive: false }
    );

    // Keyboard presenter controls
    window.addEventListener("keydown", (e) => {
      if (document.body.classList.contains("print-mode")) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      switch (e.key) {
        case "ArrowRight":
        case "ArrowDown":
        case "PageDown":
        case " ":
          if (this._overviewOpen) return;
          e.preventDefault();
          this.next();
          break;
        case "ArrowLeft":
        case "ArrowUp":
        case "PageUp":
          if (this._overviewOpen) return;
          e.preventDefault();
          this.prev();
          break;
        case "Home":
          e.preventDefault();
          this.goTo(0);
          break;
        case "End":
          e.preventDefault();
          this.goTo(this.slides.length - 1);
          break;
        case "g":
        case "G":
          e.preventDefault();
          this.toggleOverview();
          break;
        case "n":
        case "N":
          e.preventDefault();
          this.toggleNotes();
          break;
        case "f":
        case "F":
          e.preventDefault();
          this.toggleFullscreen();
          break;
        case "Escape":
          this.toggleOverview(false);
          this.toggleNotes(false);
          break;
      }
    });

    // Touch swipe support for tablets/touchscreens
    window.addEventListener(
      "touchstart",
      (e) => {
        if (e.touches.length !== 1) return;
        this._touchStartY = e.touches[0].clientY;
        this._touchStartX = e.touches[0].clientX;
      },
      { passive: true }
    );

    window.addEventListener(
      "touchend",
      (e) => {
        if (this._touchStartY === null || this._overviewOpen) return;
        const dy = this._touchStartY - e.changedTouches[0].clientY;
        const dx = this._touchStartX - e.changedTouches[0].clientX;
        this._touchStartY = null;
        this._touchStartX = null;

        const primary = Math.abs(dy) >= Math.abs(dx) ? dy : dx;
        if (Math.abs(primary) < 42) return;
        if (primary > 0) this.next();
        else this.prev();
      },
      { passive: true }
    );

    window.addEventListener("hashchange", () => {
      const idx = this._initialIndexFromHash();
      if (idx !== this.current) this.goTo(idx, { updateHash: false });
    });
  }
}
