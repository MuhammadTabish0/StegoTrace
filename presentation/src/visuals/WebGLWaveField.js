/**
 * WebGLWaveField — Tactile Architectural Topographic Wave Shader.
 * Seamlessly shifts between warm gallery alabaster paper waves (light content slides)
 * and matte obsidian silk waves (closing statement slide).
 */
export class WebGLWaveField {
  constructor(canvasEl) {
    this.canvas = canvasEl;
    this.gl = null;
    this.rafId = null;
    this.startTime = performance.now();
    this.darkMix = 0.0;
    this.targetDarkMix = 0.0;
  }

  start() {
    if (!this.canvas || document.body.classList.contains("print-mode")) return;
    const gl = this.canvas.getContext("webgl", { alpha: false, antialias: false });
    if (!gl) return;
    this.gl = gl;

    this.canvas.width = 960;
    this.canvas.height = 540;
    gl.viewport(0, 0, 960, 540);

    const vertSrc = `
      attribute vec2 a_pos;
      void main() { gl_Position = vec4(a_pos, 0.0, 1.0); }
    `;

    const fragSrc = `
      precision mediump float;
      uniform float u_time;
      uniform vec2 u_res;
      uniform float u_dark;

      void main() {
        vec2 uv = gl_FragCoord.xy / u_res;
        vec2 p = (uv - 0.5) * vec2(u_res.x / u_res.y, 1.0);
        float t = u_time * 0.16;

        // Gentle overlapping frequency wave contours (architectural topographic silk)
        float w1 = sin(p.x * 2.6 + t) * cos(p.y * 2.1 - t * 0.7);
        float w2 = sin((p.x * 0.8 - p.y * 0.9) * 3.8 + t * 0.5);
        float field = (w1 * 0.55 + w2 * 0.45) * 0.5 + 0.5;
        float contour = smoothstep(0.955, 1.0, abs(sin(field * 12.0)));

        // Light gallery alabaster surface (#F9F8F6) with warm stone contour shimmer
        vec3 lightBase = vec3(0.976, 0.973, 0.965);
        vec3 lightStone = vec3(0.915, 0.898, 0.875);
        vec3 lightCol = mix(lightBase, lightStone, 0.25 * field);
        lightCol = mix(lightCol, vec3(0.247, 0.353, 0.361), contour * 0.065);

        // Dark charcoal portfolio surface (#141517) with subtle slate-sage contour shimmer
        vec3 darkBase = vec3(0.078, 0.082, 0.090);
        vec3 darkWarm = vec3(0.145, 0.155, 0.165);
        vec3 darkCol = mix(darkBase, darkWarm, 0.35 * field);
        darkCol += vec3(0.247, 0.353, 0.361) * contour * 0.16;

        gl_FragColor = vec4(mix(lightCol, darkCol, u_dark), 1.0);
      }
    `;

    const vs = this._compile(gl.VERTEX_SHADER, vertSrc);
    const fs = this._compile(gl.FRAGMENT_SHADER, fragSrc);
    if (!vs || !fs) return;

    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(
      gl.ARRAY_BUFFER,
      new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]),
      gl.STATIC_DRAW
    );

    const loc = gl.getAttribLocation(prog, "a_pos");
    gl.useProgram(prog);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    this.uTime = gl.getUniformLocation(prog, "u_time");
    this.uRes = gl.getUniformLocation(prog, "u_res");
    this.uDark = gl.getUniformLocation(prog, "u_dark");
    gl.uniform2f(this.uRes, 960, 540);

    const tick = (now) => {
      this.darkMix += (this.targetDarkMix - this.darkMix) * 0.07;
      gl.uniform1f(this.uTime, (now - this.startTime) * 0.001);
      gl.uniform1f(this.uDark, this.darkMix);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
      this.rafId = requestAnimationFrame(tick);
    };
    this.rafId = requestAnimationFrame(tick);
  }

  setDarkMode(isDark) {
    this.targetDarkMix = isDark ? 1.0 : 0.0;
  }

  stop() {
    if (this.rafId) cancelAnimationFrame(this.rafId);
    this.rafId = null;
  }

  _compile(type, source) {
    const s = this.gl.createShader(type);
    this.gl.shaderSource(s, source);
    this.gl.compileShader(s);
    return this.gl.getShaderParameter(s, this.gl.COMPILE_STATUS) ? s : null;
  }
}
