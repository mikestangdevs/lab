// WebGL2 renderer: static city geometry, one instanced draw call for all agents,
// one instanced draw call for signals / hazards / hover overlays.

const VS_FLAT = `#version 300 es
layout(location=0) in vec2 a_pos;
layout(location=1) in vec4 a_col;
layout(location=2) in float a_dist;
uniform vec4 u_view;
out vec4 v_col;
out float v_dist;
void main() {
  gl_Position = vec4((a_pos.x - u_view.x) * u_view.z, (a_pos.y - u_view.y) * u_view.w, 0.0, 1.0);
  v_col = a_col;
  v_dist = a_dist;
}`;
const FS_FLAT = `#version 300 es
precision mediump float;
in vec4 v_col;
in float v_dist;
uniform float u_alpha;
out vec4 o;
void main() {
  if (v_dist >= 0.0 && fract(v_dist / 9.0) > 0.42) discard;   // dashed lane lines
  float a = v_col.a * u_alpha;
  o = vec4(v_col.rgb * a, a);
}`;

const VS_AGENT = `#version 300 es
layout(location=0) in vec2 a_corner;
layout(location=1) in vec4 a_inst;     // x, y, speed_norm, heading
uniform vec4 u_view;
uniform float u_zoom;                  // css px per metre
uniform float u_minPx;
uniform float u_glowPx;
out vec2 v_p;
out vec2 v_half;
out float v_mpp;
out float v_glow;
out vec3 v_col;
vec3 ramp(float s) {
  vec3 jam  = vec3(1.00, 0.10, 0.78);   // magenta: gridlocked
  vec3 stop = vec3(1.00, 0.15, 0.36);   // hot crimson: stopped
  vec3 slow = vec3(1.00, 0.66, 0.12);   // amber: slowing
  vec3 mid  = vec3(0.10, 0.86, 1.00);   // cyan: flowing
  vec3 fast = vec3(0.18, 1.00, 0.62);   // emerald: free flow
  if (s < 0.06) return mix(jam, stop, s / 0.06);
  if (s < 0.38) return mix(stop, slow, (s - 0.06) / 0.32);
  if (s < 0.68) return mix(slow, mid, (s - 0.38) / 0.30);
  return mix(mid, fast, clamp((s - 0.68) / 0.32, 0.0, 1.0));
}
void main() {
  vec2 hm = vec2(2.2, 0.92);                       // half length / half width in metres
  float lenPx = 2.0 * hm.x * u_zoom;
  float k = max(1.0, u_minPx / lenPx);             // keep a minimum on-screen size
  float tiny = clamp((k - 1.0) * 1.5, 0.0, 1.0);
  hm = vec2(hm.x, mix(hm.y, hm.x * 0.8, tiny)) * k; // become round dots when tiny
  float mpp = 1.0 / u_zoom;
  float glowM = u_glowPx * mpp;
  vec2 ext = hm + vec2(glowM + mpp);
  vec2 p = a_corner * ext;
  float c = cos(a_inst.w), s = sin(a_inst.w);
  vec2 w = a_inst.xy + vec2(c * p.x - s * p.y, s * p.x + c * p.y);
  gl_Position = vec4((w.x - u_view.x) * u_view.z, (w.y - u_view.y) * u_view.w, 0.0, 1.0);
  v_p = p; v_half = hm; v_mpp = mpp; v_glow = glowM;
  v_col = ramp(a_inst.z);
}`;
const FS_AGENT = `#version 300 es
precision mediump float;
in vec2 v_p;
in vec2 v_half;
in float v_mpp;
in float v_glow;
in vec3 v_col;
uniform float u_glowAmt;
out vec4 o;
void main() {
  float r = min(v_half.x, v_half.y) * 0.55;
  vec2 q = abs(v_p) - v_half + r;
  float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
  float core = 1.0 - smoothstep(-0.5 * v_mpp, 0.75 * v_mpp, d);
  float glow = exp(-max(d, 0.0) / max(v_glow * 0.4, 1e-4)) * u_glowAmt;
  vec3 col = mix(v_col, vec3(1.0), 0.18 * core);
  // premultiplied: opaque core + semi-additive halo
  o = vec4(col * (core + glow * (1.0 - core)), core + 0.35 * glow * (1.0 - core));
}`;

const VS_SPRITE = `#version 300 es
layout(location=0) in vec2 a_corner;
layout(location=1) in vec4 a_rect;     // cx, cy, hx, hy (metres)
layout(location=2) in vec4 a_col;
layout(location=3) in vec2 a_kind;     // kind, min half size px
uniform vec4 u_view;
uniform float u_zoom;
out vec2 v_p;
out vec2 v_half;
out vec4 v_col;
flat out int v_kind;
out float v_mpp;
void main() {
  int kind = int(a_kind.x + 0.5);
  float mpp = 1.0 / u_zoom;
  vec2 hm = a_rect.zw;
  float minM = a_kind.y * mpp;
  if (kind == 2) { hm = vec2(max(hm.x, minM)); }
  else { hm = max(hm, vec2(minM)); }
  vec2 ext = kind == 2 ? hm * 3.2 : hm + vec2(2.0 * mpp);
  vec2 p = a_corner * ext;
  vec2 w = a_rect.xy + p;
  gl_Position = vec4((w.x - u_view.x) * u_view.z, (w.y - u_view.y) * u_view.w, 0.0, 1.0);
  v_p = p; v_half = hm; v_col = a_col; v_kind = kind; v_mpp = mpp;
}`;
const FS_SPRITE = `#version 300 es
precision mediump float;
in vec2 v_p;
in vec2 v_half;
in vec4 v_col;
flat in int v_kind;
in float v_mpp;
uniform float u_time;
out vec4 o;
float boxd(vec2 p, vec2 h) { vec2 q = abs(p) - h; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0); }
void main() {
  float a = 0.0;
  vec3 col = v_col.rgb;
  if (v_kind == 0) {                       // soft filled rect
    a = 1.0 - smoothstep(-0.5 * v_mpp, 0.5 * v_mpp, boxd(v_p, v_half));
  } else if (v_kind == 1) {                // pulsing hazard bar, diagonal stripes
    float d = boxd(v_p, v_half);
    float inside = 1.0 - smoothstep(-0.5 * v_mpp, 0.5 * v_mpp, d);
    float halo = exp(-max(d, 0.0) / (6.0 * v_mpp)) * 0.55;
    float stripe = step(0.5, fract((v_p.x + v_p.y) / max(2.4, 5.0 * v_mpp)));
    float pulse = 0.6 + 0.4 * sin(u_time * 7.0);
    col = mix(col, vec3(1.0, 0.85, 0.85), stripe * 0.35 * inside);
    a = max(inside * (0.75 + 0.25 * stripe), halo * (1.0 - inside)) * pulse;
  } else if (v_kind == 2) {                // glowing signal dot
    float d = length(v_p) - v_half.x;
    float core = 1.0 - smoothstep(-0.6 * v_mpp, 0.6 * v_mpp, d);
    float glow = exp(-max(d, 0.0) / (v_half.x * 0.7)) * 0.7;
    col = mix(col, vec3(1.0), core * 0.35);
    a = max(core, glow);
  } else if (v_kind == 3) {                // pulsing translucent fill
    float inside = 1.0 - smoothstep(-0.5 * v_mpp, 0.5 * v_mpp, boxd(v_p, v_half));
    a = inside * (0.55 + 0.45 * sin(u_time * 7.0));
  } else {                                 // outline (hover)
    float d = abs(boxd(v_p, v_half));
    a = 1.0 - smoothstep(0.6 * v_mpp, 1.6 * v_mpp, d);
  }
  a *= v_col.a;
  o = vec4(col * a, a);
}`;

function compile(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('shader: ' + gl.getShaderInfoLog(s));
  return s;
}
function program(gl, vs, fs) {
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, vs));
  gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link: ' + gl.getProgramInfoLog(p));
  const u = {};
  const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i); u[info.name] = gl.getUniformLocation(p, info.name); }
  return { p, u };
}
function hex(h, a = 1) {
  const n = parseInt(h.slice(1), 16);
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255, a];
}

export class Renderer {
  constructor(gl, geo, maxAgents) {
    this.gl = gl;
    this.geo = geo;
    this.flat = program(gl, VS_FLAT, FS_FLAT);
    this.agent = program(gl, VS_AGENT, FS_AGENT);
    this.sprite = program(gl, VS_SPRITE, FS_SPRITE);
    this.buildStatic();

    const quad = new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]);
    this.quadBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.quadBuf);
    gl.bufferData(gl.ARRAY_BUFFER, quad, gl.STATIC_DRAW);

    // agents: one interleaved vec4 per instance, uploaded straight from WASM memory
    this.agentVao = gl.createVertexArray();
    gl.bindVertexArray(this.agentVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.quadBuf);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.agentBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.agentBuf);
    gl.bufferData(gl.ARRAY_BUFFER, maxAgents * 16, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 16, 0);
    gl.vertexAttribDivisor(1, 1);

    // sprites: [cx, cy, hx, hy, r, g, b, a, kind, minPx]
    this.spriteCap = geo.nx * geo.ny * 8 + geo.numRoads * 2 + 16;
    this.spriteData = new Float32Array(this.spriteCap * 10);
    this.spriteVao = gl.createVertexArray();
    gl.bindVertexArray(this.spriteVao);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.quadBuf);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.spriteBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.spriteBuf);
    gl.bufferData(gl.ARRAY_BUFFER, this.spriteData.byteLength, gl.DYNAMIC_DRAW);
    const st = 40;
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, st, 0); gl.vertexAttribDivisor(1, 1);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, st, 16); gl.vertexAttribDivisor(2, 1);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 2, gl.FLOAT, false, st, 32); gl.vertexAttribDivisor(3, 1);
    gl.bindVertexArray(null);
  }

  // ---------- static city geometry ----------
  buildStatic() {
    const gl = this.gl, g = this.geo;
    const tris = [], lines = [], detail = [];
    const V = (arr, x, y, c, d = -1) => arr.push(x, y, c[0], c[1], c[2], c[3], d);
    const rect = (x0, y0, x1, y1, c) => {
      V(tris, x0, y0, c); V(tris, x1, y0, c); V(tris, x0, y1, c);
      V(tris, x1, y0, c); V(tris, x1, y1, c); V(tris, x0, y1, c);
    };
    const line = (arr, x0, y0, x1, y1, c, dashed = false) => {
      const L = Math.hypot(x1 - x0, y1 - y0);
      V(arr, x0, y0, c, dashed ? 0 : -1); V(arr, x1, y1, c, dashed ? L : -1);
    };
    let seed = 1337;
    const rnd = () => ((seed = (seed * 1103515245 + 12345) >>> 0) / 4294967296);
    const RH = g.roadHalf, SW = 3.5; // sidewalk
    const xs = [], ys = [];
    for (let i = 0; i < g.nx; i++) xs.push(g.margin + i * g.dx);
    for (let j = 0; j < g.ny; j++) ys.push(g.margin + j * g.dy);
    const xb = [0, ...xs, g.worldW], yb = [0, ...ys, g.worldH];
    const blockCol = hex('#0a101c'), edgeCol = hex('#16233a', 0.9);
    // city blocks subdivided into lots of slightly varying shade
    for (let a = 0; a + 1 < xb.length; a++) {
      for (let b = 0; b + 1 < yb.length; b++) {
        const x0 = xb[a] + (a > 0 ? RH + SW : 0), x1 = xb[a + 1] - (a + 1 < xb.length - 1 ? RH + SW : 0);
        const y0 = yb[b] + (b > 0 ? RH + SW : 0), y1 = yb[b + 1] - (b + 1 < yb.length - 1 ? RH + SW : 0);
        if (x1 - x0 < 10 || y1 - y0 < 10) continue;
        rect(x0, y0, x1, y1, blockCol);
        const nc = 2 + Math.floor(rnd() * 4), nr = 1 + Math.floor(rnd() * 3);
        const gap = 5;
        for (let c = 0; c < nc; c++) for (let r = 0; r < nr; r++) {
          const lx0 = x0 + gap + (x1 - x0 - gap) * c / nc, lx1 = x0 + (x1 - x0 - gap) * (c + 1) / nc;
          const ly0 = y0 + gap + (y1 - y0 - gap) * r / nr, ly1 = y0 + (y1 - y0 - gap) * (r + 1) / nr;
          const k = rnd();
          const shade = [0.045 + k * 0.03, 0.065 + k * 0.035, 0.105 + k * 0.05, 1];
          rect(lx0, ly0, lx1, ly1, shade);
        }
        // block outline
        line(lines, x0, y0, x1, y0, edgeCol); line(lines, x1, y0, x1, y1, edgeCol);
        line(lines, x1, y1, x0, y1, edgeCol); line(lines, x0, y1, x0, y0, edgeCol);
      }
    }
    const curb = hex('#24344f', 0.95), median = hex('#3a6ea8', 0.55);
    const lane = hex('#7f9cc4', 0.33), stop = hex('#c9d6ea', 0.45);
    const B = g.boxHalf;
    // horizontal roads
    for (let j = 0; j < g.ny; j++) for (let i = 0; i + 1 < g.nx; i++) {
      const xa = xs[i] + B, xb2 = xs[i + 1] - B, y = ys[j];
      line(lines, xa, y - RH, xb2, y - RH, curb); line(lines, xa, y + RH, xb2, y + RH, curb);
      line(lines, xa, y - g.median, xb2, y - g.median, median); line(lines, xa, y + g.median, xb2, y + g.median, median);
      for (let l = 1; l < g.lanes; l++) {
        const o = g.median + l * g.laneW;
        line(detail, xa, y - o, xb2, y - o, lane, true); line(detail, xa, y + o, xb2, y + o, lane, true);
      }
      // stop lines: eastbound at the east end (south half), westbound at west end (north half)
      line(detail, xb2, y + g.median, xb2, y + RH, stop); line(detail, xa, y - RH, xa, y - g.median, stop);
    }
    // vertical roads
    for (let j = 0; j + 1 < g.ny; j++) for (let i = 0; i < g.nx; i++) {
      const ya = ys[j] + B, yb2 = ys[j + 1] - B, x = xs[i];
      line(lines, x - RH, ya, x - RH, yb2, curb); line(lines, x + RH, ya, x + RH, yb2, curb);
      line(lines, x - g.median, ya, x - g.median, yb2, median); line(lines, x + g.median, ya, x + g.median, yb2, median);
      for (let l = 1; l < g.lanes; l++) {
        const o = g.median + l * g.laneW;
        line(detail, x - o, ya, x - o, yb2, lane, true); line(detail, x + o, ya, x + o, yb2, lane, true);
      }
      // southbound (west half) stops at the south end, northbound (east half) at the north end
      line(detail, x - RH, yb2, x - g.median, yb2, stop); line(detail, x + g.median, ya, x + RH, ya, stop);
    }
    // intersection box corners (curb returns)
    for (let j = 0; j < g.ny; j++) for (let i = 0; i < g.nx; i++) {
      const x = xs[i], y = ys[j];
      for (const sx of [-1, 1]) for (const sy of [-1, 1]) {
        const hasH = (sx < 0 ? i > 0 : i + 1 < g.nx), hasV = (sy < 0 ? j > 0 : j + 1 < g.ny);
        const cx = x + sx * RH, cy = y + sy * RH;
        if (hasH) line(lines, cx, cy, x + sx * B, cy, curb); else line(lines, x + sx * RH, y - RH, x + sx * RH, y + RH, curb);
        if (hasV) line(lines, cx, cy, cx, y + sy * B, curb); else line(lines, x - RH, y + sy * RH, x + RH, y + sy * RH, curb);
      }
    }
    const mk = (data) => {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      const buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 28, 0);
      gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 8);
      gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 1, gl.FLOAT, false, 28, 24);
      gl.bindVertexArray(null);
      return { vao, count: data.length / 7 };
    };
    this.sTris = mk(tris);
    this.sLines = mk(lines);
    this.sDetail = mk(detail);
  }

  // ---------- per-frame ----------
  /**
   * @param cam {x, y, zoom} zoom = CSS px per metre
   * @param agents Float32Array view into WASM memory, n agents
   */
  draw(cam, cssW, cssH, agents, n, sprites, nSprites, time) {
    const gl = this.gl;
    gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.clearColor(0x07 / 255, 0x0a / 255, 0x11 / 255, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    const view = [cam.x, cam.y, 2 * cam.zoom / cssW, -2 * cam.zoom / cssH];

    // static layers
    const f = this.flat;
    gl.useProgram(f.p);
    gl.uniform4fv(f.u.u_view, view);
    gl.uniform1f(f.u.u_alpha, 1);
    gl.bindVertexArray(this.sTris.vao); gl.drawArrays(gl.TRIANGLES, 0, this.sTris.count);
    gl.bindVertexArray(this.sLines.vao); gl.drawArrays(gl.LINES, 0, this.sLines.count);
    const detailA = Math.min(1, Math.max(0, (cam.zoom - 0.35) / 1.2));
    if (detailA > 0.01) {
      gl.uniform1f(f.u.u_alpha, detailA);
      gl.bindVertexArray(this.sDetail.vao); gl.drawArrays(gl.LINES, 0, this.sDetail.count);
    }

    // sprites under the cars: hazard fills
    // agents: single instanced draw call
    if (n > 0) {
      const a = this.agent;
      gl.useProgram(a.p);
      gl.uniform4fv(a.u.u_view, view);
      gl.uniform1f(a.u.u_zoom, cam.zoom);
      gl.uniform1f(a.u.u_minPx, 2.6);
      const glowPx = cam.zoom < 1 ? 2.2 : 3.5;
      gl.uniform1f(a.u.u_glowPx, glowPx);
      gl.uniform1f(a.u.u_glowAmt, cam.zoom < 0.5 ? 0.35 : 0.6);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.agentBuf);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, agents, 0, n * 4);
      gl.bindVertexArray(this.agentVao);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    }

    // signals, hazards, hover: single instanced draw call on top
    if (nSprites > 0) {
      const s = this.sprite;
      gl.useProgram(s.p);
      gl.uniform4fv(s.u.u_view, view);
      gl.uniform1f(s.u.u_zoom, cam.zoom);
      gl.uniform1f(s.u.u_time, time);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.spriteBuf);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, sprites, 0, nSprites * 10);
      gl.bindVertexArray(this.spriteVao);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nSprites);
    }
    gl.bindVertexArray(null);
  }
}
