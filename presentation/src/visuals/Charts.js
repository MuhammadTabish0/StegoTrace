import { BENCHMARK_DATA } from "../data/slides.js";

/**
 * Architectural Editorial Chart.js Benchmark Visualization.
 * Uses deep Slate-Sage (#3F5A5C) for StegoTrace vs Muted Terracotta (#B5493A) for Traditional LSB.
 */
export function mountBenchmarkChart(canvasEl, { isPrintMode = false } = {}) {
  if (!canvasEl || typeof window.Chart === "undefined") return null;

  const ctx = canvasEl.getContext("2d");

  return new window.Chart(ctx, {
    type: "bar",
    data: {
      labels: BENCHMARK_DATA.labels,
      datasets: [
        {
          label: "StegoTrace (Ours)",
          data: BENCHMARK_DATA.stegoTraceBer,
          backgroundColor: "#3F5A5C",
          borderColor: "#2C4143",
          borderWidth: 1.5,
          borderRadius: 6,
          minBarLength: 6,
          barPercentage: 0.78,
          categoryPercentage: 0.72,
        },
        {
          label: "Traditional LSB",
          data: BENCHMARK_DATA.lsbBer,
          backgroundColor: "#B5493A",
          borderColor: "#93392C",
          borderWidth: 1.5,
          borderRadius: 6,
          minBarLength: 6,
          barPercentage: 0.78,
          categoryPercentage: 0.72,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: isPrintMode ? false : { duration: 700, easing: "easeOutQuart" },
      plugins: {
        legend: {
          position: "top",
          align: "end",
          labels: {
            color: "#141517",
            font: { family: "Inter, sans-serif", size: 15, weight: "600" },
            boxWidth: 14,
            boxHeight: 14,
            borderRadius: 3,
            useBorderRadius: true,
            padding: 20,
          },
        },
        tooltip: {
          backgroundColor: "#141517",
          titleColor: "#F7F6F3",
          bodyColor: "#E3DDD5",
          padding: 12,
          titleFont: { family: "Inter, sans-serif", size: 14, weight: "600" },
          bodyFont: { family: "JetBrains Mono, monospace", size: 13 },
          callbacks: {
            label: (item) => `${item.dataset.label}: ${Number(item.raw).toFixed(2)}% error`,
          },
        },
      },
      scales: {
        x: {
          grid: { display: false },
          border: { color: "rgba(20,21,23,0.18)" },
          ticks: {
            color: "#3E4046",
            font: { family: "Inter, sans-serif", size: 14.5, weight: "500" },
            padding: 8,
          },
        },
        y: {
          min: 0,
          max: 62,
          border: { display: false },
          grid: { color: "rgba(20,21,23,0.08)" },
          title: {
            display: true,
            text: "Bit Error Rate (%) — Lower is Better",
            color: "#767570",
            font: { family: "Inter, sans-serif", size: 14.5, weight: "500" },
            padding: { bottom: 10 },
          },
          ticks: {
            stepSize: 10,
            color: "#767570",
            font: { family: "JetBrains Mono, monospace", size: 13.5 },
            callback: (val) => `${val}%`,
          },
        },
      },
    },
  });
}
