// WebGL2 night-city renderer (no libraries).
//
// Frame = HDR scene pass into a (multisampled) half-float framebuffer:
//   sky (fullscreen) -> procedural wet-asphalt ground -> instanced buildings with
//   procedural lit windows -> ONE instanced draw for every agent (read straight
//   from the zero-copy WASM render buffer) -> roadblock barriers -> additive
//   sprites (signal halos, aviation beacons, roadblock beacons, hover).
// then bloom: bright-pass at 1/2 res, separable Gaussian blur on a 4-level
// chain (1/2 .. 1/16), additive composite + ACES tone-map + vignette + dither.
//
// World mapping: sim (x, y) metres with y pointing down/south -> GL (X=x, Y=up, Z=y).

const GLSL_COMMON = `
uniform mat4 u_vp;
uniform vec3 u_eye;
uniform vec3 u_fogCol;
uniform float u_fogDen;
uniform float u_time;
vec3 applyFog(vec3 c, vec3 wp) {
  float d = length(wp - u_eye);
  float f = 1.0 - exp(-d * u_fogDen);
  return mix(c, u_fogCol, f * 0.92);
}
float hash12(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}
float hash11(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
`;

// ---------------------------------------------------------------- sky
const VS_FULL = `#version 300 es
layout(location=0) in vec2 a_pos;
out vec2 v_uv;
void main() { v_uv = a_pos * 0.5 + 0.5; gl_Position = vec4(a_pos, 0.0, 1.0); }`;

const FS_SKY = `#version 300 es
precision highp float;
precision highp int;
in vec2 v_uv;
uniform mat4 u_invVp;
uniform vec3 u_eye;
uniform vec3 u_fogCol;
out vec4 o;
float h3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
void main() {
  vec4 p = u_invVp * vec4(v_uv * 2.0 - 1.0, 1.0, 1.0);
  vec3 d = normalize(p.xyz / p.w - u_eye);
  float e = d.y;
  vec3 zen = vec3(0.002, 0.004, 0.014);
  vec3 hor = vec3(0.050, 0.035, 0.070);   // light-polluted horizon (violet/amber)
  vec3 c = mix(hor, zen, smoothstep(-0.02, 0.45, e));
  c += vec3(0.10, 0.045, 0.02) * exp(-max(e, 0.0) * 18.0) * 0.6;  // sodium haze band
  // sparse stars
  vec3 q = d * 420.0;
  vec3 id = floor(q);
  float s = h3(id);
  float star = step(0.9965, s) * (1.0 - smoothstep(0.1, 0.5, length(fract(q) - 0.5))) * smoothstep(0.05, 0.4, e);
  c += vec3(0.7, 0.8, 1.0) * star * 0.5;
  if (e < 0.0) c = mix(c, u_fogCol, (1.0 - smoothstep(-0.05, 0.0, e)));
  o = vec4(c, 1.0);
}`;

// ---------------------------------------------------------------- ground
const VS_GROUND = `#version 300 es
layout(location=0) in vec2 a_pos;
${GLSL_COMMON}
out vec3 v_wp;
void main() {
  v_wp = vec3(a_pos.x, 0.0, a_pos.y);
  gl_Position = u_vp * vec4(v_wp, 1.0);
}`;

const FS_GROUND = `#version 300 es
precision highp float;
precision highp int;
${GLSL_COMMON}
in vec3 v_wp;
uniform vec4 u_g0;   // margin, dx, dy, roadHalf
uniform vec4 u_g1;   // nx-1, ny-1, boxHalf, median
uniform vec4 u_g2;   // laneW, lanes, worldW, worldH
out vec4 o;

// anti-aliased line of half width hw at distance d; widened to >= 1px with
// coverage-preserving attenuation so thin markings don't shimmer at altitude
float aline(float d, float hw, float fw) {
  float w = max(hw, fw);
  return clamp((w + fw - d) / (2.0 * fw), 0.0, 1.0) * (hw / w);
}
float dashes(float t, float period, float duty, float fw) {
  float f = fract(t / period);
  float pf = fw / period;
  float a = smoothstep(0.0, pf * 2.0, f) * (1.0 - smoothstep(duty - pf * 2.0, duty, f));
  return mix(a, duty, smoothstep(0.08, 0.25, pf));
}

// markings + lamp pools for one road axis; a = signed cross offset, t = along coordinate,
// tn = along offset to nearest node (signed), fw = metres per pixel
vec4 road(float a, float t, float tn, float fw, float RH, float B, float M, float LW, float lanes) {
  float aa = abs(a);
  float atn = abs(tn);
  vec3 m = vec3(0.0);
  float paint = 0.0;
  if (atn > B) {
    // lane dividers (dashed white)
    for (int k = 1; k < 4; k++) {
      if (float(k) >= lanes) break;
      float off = M + LW * float(k);
      paint += aline(abs(aa - off), 0.07, fw) * dashes(t, 9.0, 0.35, fw) * 0.55;
    }
    // double yellow median
    float my = aline(abs(aa - M + 0.0) , 0.075, fw) + aline(abs(aa - M + 0.28), 0.075, fw);
    m += vec3(0.55, 0.38, 0.08) * my * 0.6;
    // solid edge line
    paint += aline(abs(aa - (RH - 0.35)), 0.08, fw) * 0.5;
    // stop bar on the approach side (right-hand traffic: the side with a*sign(tn) > 0 approaches the node)
    float side = a * sign(-tn);
    paint += aline(abs(atn - B - 0.25), 0.22, fw) * step(M, -side) * step(-side, RH) * 0.75;
  } else if (atn > RH + 0.25) {
    // zebra crossing just outside the box
    float z = aline(abs(fract(a / 1.2) - 0.5) * 1.2, 0.3, fw);
    paint += z * step(aa, RH - 0.3) * 0.5;
  }
  return vec4(m + vec3(0.85, 0.88, 0.95) * paint, paint);
}

float vnoise(vec2 x) {
  vec2 i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
void main() {
  vec2 p = v_wp.xz;
  float fw = max(length(fwidth(p)), 1e-4);
  float MG = u_g0.x, DX = u_g0.y, DY = u_g0.z, RH = u_g0.w;
  float NI = u_g1.x, NJ = u_g1.y, B = u_g1.z, M = u_g1.w;
  float LW = u_g2.x, LANES = u_g2.y;

  vec2 g = vec2((p.x - MG) / DX, (p.y - MG) / DY);
  vec2 gi = clamp(floor(g + 0.5), vec2(0.0), vec2(NI, NJ));
  vec2 node = vec2(MG + gi.x * DX, MG + gi.y * DY);
  vec2 dn = p - node;                       // offset from nearest node
  float lo = -RH, hix = MG + NI * DX + RH, hiy = MG + NJ * DY + RH;
  bool inX = p.x > MG - RH && p.x < hix;
  bool inY = p.y > MG - RH && p.y < hiy;
  bool vroad = abs(dn.x) < RH && inY;       // avenue (runs along y)
  bool hroad = abs(dn.y) < RH && inX;       // street (runs along x)
  bool walkV = abs(dn.x) < RH + 4.0 && inY;
  bool walkH = abs(dn.y) < RH + 4.0 && inX;

  // base materials (linear HDR)
  vec3 asphalt = vec3(0.010, 0.012, 0.017);
  vec3 walk = vec3(0.030, 0.031, 0.036);
  vec3 lot = vec3(0.012, 0.013, 0.016);
  float inWorld = step(-60.0, p.x) * step(p.x, u_g2.z + 60.0) * step(-60.0, p.y) * step(p.y, u_g2.w + 60.0);

  vec3 c;
  float wet = 0.0;
  if (vroad || hroad) {
    c = asphalt;
    wet = 1.0;
    vec4 mk = vec4(0.0);
    bool box = vroad && hroad;
    if (!box) {
      mk = vroad ? road(dn.x, p.y, dn.y, fw, RH, B, M, LW, LANES) : road(-dn.y, p.x, -dn.x, fw, RH, B, M, LW, LANES);
      // markings on wet asphalt are dimmer and slightly blue-shifted
      c += mk.rgb * 0.045;
    }
  } else if (walkV || walkH) {
    c = walk;
    // curb highlight
    float cd = min(vroad ? 99.0 : abs(abs(dn.x) - RH), hroad ? 99.0 : abs(abs(dn.y) - RH));
    c += vec3(0.05) * aline(cd, 0.12, fw) * 0.5;
  } else {
    c = lot;
    // faint plaza tiling noise
    c *= 0.85 + 0.3 * vnoise(p / 6.0);
  }
  c *= mix(0.55, 1.0, inWorld);

  // street-lamp pools (warm sodium + cool LED) along sidewalks every 34 m
  float lamp = 0.0;
  if (inX && abs(abs(dn.y) - RH - 1.0) < 26.0) {
    float t = p.x / 34.0;
    float dx = (fract(t) - 0.5) * 34.0;
    float dy = abs(dn.y) - RH - 1.0;
    lamp += exp(-(dx * dx + dy * dy) / 90.0);
  }
  if (inY && abs(abs(dn.x) - RH - 1.0) < 26.0) {
    float t = p.y / 34.0;
    float dy = (fract(t) - 0.5) * 34.0;
    float dx = abs(dn.x) - RH - 1.0;
    lamp += exp(-(dx * dx + dy * dy) / 90.0);
  }
  vec3 lampCol = mix(vec3(1.0, 0.62, 0.30), vec3(0.75, 0.85, 1.0), step(0.5, hash12(gi * 7.0)));
  // at altitude the pools average into a soft warm street grid
  float lampFar = smoothstep(0.5, 4.0, fw);
  c += lampCol * mix(lamp * 0.085, 0.022 * float(vroad || hroad || walkV || walkH), lampFar) * inWorld;

  // wet sheen: fresnel reflection of the light-polluted sky + puddle variation
  vec3 V = normalize(u_eye - v_wp);
  float fres = pow(1.0 - clamp(V.y, 0.0, 1.0), 4.0);
  float puddle = smoothstep(0.35, 0.75, vnoise(p / 7.0) * 0.6 + vnoise(p / 23.0) * 0.4);
  c += vec3(0.05, 0.04, 0.07) * fres * wet * (0.4 + 0.6 * puddle);

  o = vec4(applyFog(c, v_wp), 1.0);
}`;

// ---------------------------------------------------------------- buildings
const VS_BLD = `#version 300 es
layout(location=0) in vec3 a_pos;      // unit box: x,z in [-1,1], y in [0,1]
layout(location=1) in vec3 a_nrm;
layout(location=2) in vec4 a_box;      // cx, cz, hx, hz
layout(location=3) in vec4 a_info;     // height, seed, base y, style
${GLSL_COMMON}
out vec3 v_wp;
out vec3 v_n;
out vec2 v_uv;      // facade coords in metres (u along face, v = height above base)
flat out vec4 v_info;
flat out vec2 v_half;
void main() {
  vec3 wp = vec3(a_box.x + a_pos.x * a_box.z, a_info.z + a_pos.y * a_info.x, a_box.y + a_pos.z * a_box.w);
  v_wp = wp;
  v_n = a_nrm;
  v_uv = vec2(abs(a_nrm.x) > 0.5 ? (a_pos.z + 1.0) * a_box.w : (a_pos.x + 1.0) * a_box.z, a_pos.y * a_info.x);
  v_info = a_info;
  v_half = a_box.zw;
  gl_Position = u_vp * vec4(wp, 1.0);
}`;

const FS_BLD = `#version 300 es
precision highp float;
precision highp int;
${GLSL_COMMON}
in vec3 v_wp;
in vec3 v_n;
in vec2 v_uv;
flat in vec4 v_info;
flat in vec2 v_half;
uniform float u_winGain;
out vec4 o;

vec3 winColor(float h) {
  if (h < 0.66) return vec3(1.0, 0.62, 0.28);        // warm tungsten
  if (h < 0.80) return vec3(1.0, 0.80, 0.52);        // pale gold
  if (h < 0.92) return vec3(0.70, 0.84, 1.0);        // cool white LED
  return vec3(0.30, 0.86, 1.0);                      // cyan
}

void main() {
  float H = v_info.x, seed = v_info.y, style = v_info.w;
  vec3 V = normalize(u_eye - v_wp);
  vec3 c;
  if (v_n.y > 0.5) {
    // roof: dark with faint mechanical clutter, a lit crown edge on some towers
    vec2 r = v_wp.xz;
    c = vec3(0.010, 0.011, 0.014) * (0.7 + 0.6 * hash12(floor(r / 4.0) + seed));
  } else {
    float faceSeed = seed * 13.1 + dot(v_n, vec3(1.7, 0.0, 3.1));
    // facade layout varies per building
    float floorH = 3.4 + fract(seed * 7.3) * 1.0;
    float colW = 2.6 + fract(seed * 3.7) * 2.2;
    vec2 cell = vec2(v_uv.x / colW, v_uv.y / floorH);
    vec2 id = floor(cell);
    vec2 f = fract(cell);
    vec2 fwc = fwidth(cell);
    float winW = 0.62 + fract(seed * 5.1) * 0.3;     // fraction of cell that is glass
    float winHt = 0.55 + fract(seed * 9.7) * 0.3;
    vec2 aa = max(fwc, vec2(1e-4));
    float wx = smoothstep(0.5 - winW * 0.5 - aa.x, 0.5 - winW * 0.5 + aa.x, f.x) * (1.0 - smoothstep(0.5 + winW * 0.5 - aa.x, 0.5 + winW * 0.5 + aa.x, f.x));
    float wy = smoothstep(0.5 - winHt * 0.5 - aa.y, 0.5 - winHt * 0.5 + aa.y, f.y) * (1.0 - smoothstep(0.5 + winHt * 0.5 - aa.y, 0.5 + winHt * 0.5 + aa.y, f.y));
    float win = wx * wy;
    float litFrac = 0.07 + fract(seed * 2.9) * 0.26;
    // whole floors lit/dark in office towers (style > 0.5) -> horizontal bands
    float floorLit = hash12(vec2(id.y, faceSeed));
    float h = hash12(id + faceSeed * 1.37);
    float lit = step(h, litFrac);
    if (style > 0.6) lit = step(floorLit, litFrac * 1.2) * step(0.12, h);
    float hc = hash12(id * 1.91 + faceSeed);
    vec3 wc = winColor(style > 0.8 ? 0.85 + 0.15 * hc : hc);
    float inten = 0.25 + 1.1 * hash12(id + 91.0 + seed) * hash12(id * 0.37 + seed);
    vec3 lightW = wc * inten * lit;
    // average emission for when windows are sub-pixel (prevents moire / sparkle)
    vec3 avgW = mix(vec3(1.0, 0.62, 0.30), vec3(0.70, 0.84, 1.0), style > 0.8 ? 0.8 : 0.22) * litFrac * 0.30 * winW * winHt;
    float lod = smoothstep(0.35, 0.9, max(fwc.x, fwc.y));
    vec3 em = mix(lightW * win, avgW, lod);
    // dark glass facade with sky/city-glow reflection, unlit glass a bit bluer
    float fres = pow(1.0 - clamp(dot(V, v_n), 0.0, 1.0), 3.0);
    vec3 glass = vec3(0.003, 0.005, 0.011) + vec3(0.014, 0.016, 0.036) * fres;
    vec3 frame = vec3(0.006, 0.006, 0.008);
    c = mix(frame, glass, mix(win, winW * winHt, lod));
    // warm up-light from the street on the lowest floors
    c += vec3(0.05, 0.032, 0.018) * exp(-max(v_wp.y, 0.0) / 7.0);
    // lobby: ground floor often brightly lit
    c += vec3(1.0, 0.8, 0.55) * 0.45 * step(v_uv.y, floorH) * step(0.55, fract(seed * 4.3)) * win;
    c += em * u_winGain * step(floorH, v_uv.y);
    // crown light band on some tall towers
    float crown = step(110.0, H) * step(0.45, fract(seed * 6.7));
    vec3 crownCol = fract(seed * 8.9) < 0.5 ? vec3(0.55, 0.85, 1.0) : (fract(seed * 8.9) < 0.8 ? vec3(1.0, 0.75, 0.45) : vec3(0.85, 0.5, 1.0));
    float topD = (v_info.z + H) - v_wp.y;
    c += crownCol * crown * 1.6 * ((1.0 - smoothstep(2.5, 3.5, topD)) * smoothstep(0.0, 0.4, topD));
    // vertical accent edges on a few towers
    float edge = min(v_uv.x, 2.0 * (abs(v_n.x) > 0.5 ? v_half.y : v_half.x) - v_uv.x);
    float accent = step(0.82, fract(seed * 11.3)) * step(80.0, H);
    c += crownCol * accent * 0.9 * (1.0 - smoothstep(0.0, 0.45 + fwidth(v_uv.x), edge));
  }
  o = vec4(applyFog(c, v_wp), 1.0);
}`;

// ---------------------------------------------------------------- vehicles (+ roadblock barriers)
const VS_CAR = `#version 300 es
layout(location=0) in vec3 a_pos;      // unit cube [-0.5,0.5]^3, triangle strip
layout(location=1) in vec4 a_inst;     // x, y, speed_norm, heading   (straight from WASM)
${GLSL_COMMON}
uniform float u_pxScale;               // world metres per pixel at distance 1
uniform float u_minPx;                 // minimum on-screen length (px)
uniform int u_kind;                    // 0 car, 1 roadblock barrier
uniform vec3 u_dims;                   // length, width, height (m)
out vec3 v_lp;
out vec3 v_wp;
flat out vec3 v_stat;
flat out float v_far;
flat out float v_speed;
vec3 statusColor(float s) {
  vec3 stopc = vec3(1.0, 0.02, 0.045) * 3.6;   // hot crimson brake lights
  vec3 slow = vec3(1.0, 0.38, 0.02) * 3.0;     // amber
  vec3 fast = vec3(0.45, 0.85, 1.0) * 3.0;     // cyan headlights
  vec3 cruise = vec3(0.80, 0.93, 1.0) * 3.4;   // cool white
  if (s < 0.07) return stopc;
  if (s < 0.40) return mix(stopc, slow, smoothstep(0.07, 0.25, s));
  if (s < 0.62) return mix(slow, fast, smoothstep(0.40, 0.62, s));
  return mix(fast, cruise, smoothstep(0.7, 1.0, s));
}
void main() {
  vec3 c = vec3(a_inst.x, 0.0, a_inst.y);
  float dist = max(length(c - u_eye), 1.0);
  float px = dist * u_pxScale;                         // metres per pixel here
  vec3 d = u_dims;
  float k = max(1.0, u_minPx * px / d.x);
  float kw = max(1.0, u_minPx * 0.62 * px / d.y);
  float far = clamp((d.x / px - 12.0) / -8.0, 0.0, 1.0); // 1 when the car is < ~4 px long
  vec3 sz = vec3(d.x * k, mix(d.z, max(0.5, d.z * 0.5), far), d.y * kw);
  if (u_kind == 1) sz = vec3(d.x, d.z * max(1.0, min(6.0, px * 0.6)), max(d.y, px * 2.5));
  vec3 ap = a_pos;
  if (u_kind == 0 && ap.y > 0.0) {             // cabin: narrower, set back roof (fades out when far)
    ap.x = mix(ap.x * 0.56 - 0.07, ap.x, far);
    ap.z = mix(ap.z * 0.80, ap.z, far);
  }
  vec3 lp = ap * sz + vec3(0.0, 0.5 * sz.y + 0.04, 0.0);
  float cs = cos(a_inst.w), sn = sin(a_inst.w);
  // heading is atan2(dy, dx) in sim coords -> rotate local +x onto (dx, dz)
  vec3 wp = c + vec3(cs * lp.x - sn * lp.z, lp.y, sn * lp.x + cs * lp.z);
  v_lp = a_pos;
  v_wp = wp;
  v_stat = statusColor(a_inst.z);
  v_far = far;
  v_speed = a_inst.z;
  gl_Position = u_vp * vec4(wp, 1.0);
}`;

const FS_CAR = `#version 300 es
precision highp float;
precision highp int;
${GLSL_COMMON}
in vec3 v_lp;
in vec3 v_wp;
flat in vec3 v_stat;
flat in float v_far;
flat in float v_speed;
uniform int u_kind;
out vec4 o;
void main() {
  vec3 lp = v_lp;
  vec3 c;
  if (u_kind == 1) {
    // roadblock barrier: pulsing red/orange chevrons
    float stripe = step(0.5, fract((lp.x + lp.y * 0.6) * 9.0));
    float pulse = 0.7 + 0.3 * sin(u_time * 6.0);
    c = mix(vec3(1.0, 0.05, 0.015) * 2.6, vec3(1.0, 0.30, 0.0) * 2.2, stripe) * pulse;
    o = vec4(c, 1.0);
    return;
  }
  vec3 n = vec3(0.0);
  vec3 a = abs(lp);
  if (a.x > 0.48) n.x = sign(lp.x); else if (lp.y > 0.48) n.y = 1.0; else n.z = sign(lp.z);
  // close-up: dark body, headlights at the front, tail/brake lights at the back,
  // a status light strip on the roof
  vec3 body = vec3(0.016, 0.018, 0.022) + vec3(0.015, 0.014, 0.024) * step(0.5, lp.y + 0.5);
  float stopped = 1.0 - smoothstep(0.03, 0.25, v_speed);
  vec3 head = vec3(0.80, 0.90, 1.0) * (1.6 + 2.6 * smoothstep(0.1, 0.6, v_speed));
  vec3 tail = vec3(1.0, 0.03, 0.05) * (0.9 + 4.0 * stopped);
  vec3 near = body;
  float lamp = smoothstep(0.30, 0.42, abs(lp.z)) * (1.0 - smoothstep(0.0, 0.1, abs(lp.y + 0.05)));
  if (n.x > 0.5) near = mix(body, head, lamp);
  else if (n.x < -0.5) {
    float cl = smoothstep(0.26, 0.36, abs(lp.z)) * (1.0 - smoothstep(0.06, 0.16, abs(lp.y + 0.02)));
    float barL = (1.0 - smoothstep(0.02, 0.05, abs(lp.y + 0.02))) * step(abs(lp.z), 0.40) * 0.35;
    near = body + tail * max(cl, barL);
  }
  else if (n.y > 0.5) near = body + vec3(0.02, 0.025, 0.035) + v_stat * 0.25 * (1.0 - smoothstep(0.04, 0.10, abs(lp.z))) * step(abs(lp.x), 0.36);
  // far away the whole car is one emissive light bar in its status colour
  c = mix(near, v_stat, v_far);
  o = vec4(applyFog(c, v_wp), 1.0);
}`;

// ---------------------------------------------------------------- additive sprites
const VS_SPR = `#version 300 es
layout(location=0) in vec2 a_corner;   // [-1,1]^2
layout(location=1) in vec4 a_p;        // x, y(height), z, size (m)
layout(location=2) in vec4 a_col;      // rgb, intensity
layout(location=3) in vec4 a_k;        // kind, minPx, extra1, extra2
${GLSL_COMMON}
uniform float u_pxScale;
uniform vec3 u_camR;
uniform vec3 u_camU;
uniform float u_xray;
out vec2 v_q;
flat out vec4 v_col;
flat out int v_kind;
void main() {
  int kind = int(a_k.x + 0.5);
  vec3 c = a_p.xyz;
  float px = max(length(c - u_eye), 1.0) * u_pxScale;
  float s = max(a_p.w, a_k.y * px);
  vec3 wp;
  vec4 col = a_col;
  if (kind == 0) {                 // camera-facing halo
    wp = c + (u_camR * a_corner.x + u_camU * a_corner.y) * s;
    col.a *= min(1.0, pow(a_p.w / max(a_k.y * px, 1e-3), 0.6) * 1.0 + 0.35);
  } else if (kind == 1) {          // flat ground ring / disc
    wp = c + vec3(a_corner.x, 0.0, a_corner.y) * s;
  } else if (kind == 2) {          // vertical light pillar (cylindrical billboard)
    vec3 toEye = u_eye - c;
    vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), toEye + vec3(1e-3, 0.0, 0.0)));
    wp = c + side * a_corner.x * s + vec3(0.0, (a_corner.y * 0.5 + 0.5) * a_k.z, 0.0);
  } else {                         // flat ground rectangle (half extents in extra1/2)
    wp = c + vec3(a_corner.x * (a_k.z + px * 2.0), 0.0, a_corner.y * (a_k.w + px * 2.0));
  }
  if (u_xray > 0.5) col.a *= smoothstep(900.0, 3500.0, length(c - u_eye));
  v_q = a_corner;
  v_col = col;
  v_kind = kind;
  gl_Position = u_vp * vec4(wp, 1.0);
}`;

const FS_SPR = `#version 300 es
precision highp float;
precision highp int;
in vec2 v_q;
flat in vec4 v_col;
flat in int v_kind;
out vec4 o;
void main() {
  float r = length(v_q);
  float a;
  if (v_kind == 0) a = exp(-r * r * 9.0) * 1.0 + exp(-r * r * 60.0) * 2.0;
  else if (v_kind == 1) a = (smoothstep(0.80, 0.9, r) * (1.0 - smoothstep(0.92, 1.0, r))) * 1.4 + exp(-r * r * 3.0) * 0.35 * step(r, 1.0);
  else if (v_kind == 2) a = exp(-v_q.x * v_q.x * 10.0) * pow(clamp(0.5 - 0.5 * v_q.y, 0.0, 1.0), 1.6);
  else if (v_kind == 4) {
    vec2 e = abs(v_q);
    a = (1.0 - smoothstep(0.35, 1.0, e.x)) * (1.0 - smoothstep(0.35, 1.0, e.y));
  } else {
    vec2 e = abs(v_q);
    a = 0.12 + 0.88 * smoothstep(0.93, 1.0, max(e.x, e.y));
  }
  o = vec4(v_col.rgb * v_col.a * a, 0.0);
}`;

// ---------------------------------------------------------------- post
const FS_BRIGHT = `#version 300 es
precision highp float;
precision highp int;
in vec2 v_uv;
uniform sampler2D u_tex;
uniform vec2 u_texel;
uniform float u_thresh;
out vec4 o;
void main() {
  vec3 c = vec3(0.0);
  c += texture(u_tex, v_uv + u_texel * vec2(-0.5, -0.5)).rgb;
  c += texture(u_tex, v_uv + u_texel * vec2( 0.5, -0.5)).rgb;
  c += texture(u_tex, v_uv + u_texel * vec2(-0.5,  0.5)).rgb;
  c += texture(u_tex, v_uv + u_texel * vec2( 0.5,  0.5)).rgb;
  c *= 0.25;
  if (any(isnan(c)) || any(isinf(c))) c = vec3(0.0);
  c = max(c, vec3(0.0));
  float l = max(max(c.r, c.g), c.b);
  float knee = u_thresh * 0.6;
  float soft = clamp(l - u_thresh + knee, 0.0, 2.0 * knee);
  soft = soft * soft / (4.0 * knee + 1e-4);
  float w = max(soft, l - u_thresh) / max(l, 1e-4);
  o = vec4(min(c * w, vec3(60.0)), 1.0);
}`;

const FS_DOWN = `#version 300 es
precision highp float;
precision highp int;
in vec2 v_uv;
uniform sampler2D u_tex;
uniform vec2 u_texel;
out vec4 o;
void main() {
  vec3 c = texture(u_tex, v_uv).rgb * 0.5;
  c += texture(u_tex, v_uv + u_texel * vec2(-1.0, -1.0)).rgb * 0.125;
  c += texture(u_tex, v_uv + u_texel * vec2( 1.0, -1.0)).rgb * 0.125;
  c += texture(u_tex, v_uv + u_texel * vec2(-1.0,  1.0)).rgb * 0.125;
  c += texture(u_tex, v_uv + u_texel * vec2( 1.0,  1.0)).rgb * 0.125;
  o = vec4(c, 1.0);
}`;

// 9-tap Gaussian folded into 5 bilinear fetches
const FS_BLUR = `#version 300 es
precision highp float;
precision highp int;
in vec2 v_uv;
uniform sampler2D u_tex;
uniform vec2 u_dir;     // texel step along the blur axis
out vec4 o;
void main() {
  vec3 c = texture(u_tex, v_uv).rgb * 0.2270270270;
  c += texture(u_tex, v_uv + u_dir * 1.3846153846).rgb * 0.3162162162;
  c += texture(u_tex, v_uv - u_dir * 1.3846153846).rgb * 0.3162162162;
  c += texture(u_tex, v_uv + u_dir * 3.2307692308).rgb * 0.0702702703;
  c += texture(u_tex, v_uv - u_dir * 3.2307692308).rgb * 0.0702702703;
  o = vec4(c, 1.0);
}`;

const FS_COMP = `#version 300 es
precision highp float;
precision highp int;
in vec2 v_uv;
uniform sampler2D u_scene;
uniform sampler2D u_b0;
uniform sampler2D u_b1;
uniform sampler2D u_b2;
uniform sampler2D u_b3;
uniform vec4 u_bw;       // bloom level weights
uniform float u_bloom;
uniform float u_exposure;
uniform vec2 u_res;
uniform float u_time;
out vec4 o;
vec3 aces(vec3 x) {
  const float a = 2.51, b = 0.03, c = 2.43, d = 0.59, e = 0.14;
  return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}
void main() {
  vec3 s = texture(u_scene, v_uv).rgb;
  if (any(isnan(s)) || any(isinf(s))) s = vec3(0.0);
  vec3 b = texture(u_b0, v_uv).rgb * u_bw.x + texture(u_b1, v_uv).rgb * u_bw.y
         + texture(u_b2, v_uv).rgb * u_bw.z + texture(u_b3, v_uv).rgb * u_bw.w;
  vec3 c = (s + b * u_bloom) * u_exposure;
  c = aces(c);
  // gentle cool grade in the shadows
  c = mix(c, c * vec3(0.92, 0.97, 1.08), 0.5 * (1.0 - smoothstep(0.0, 0.25, dot(c, vec3(0.33)))));
  vec2 q = v_uv - 0.5;
  float vig = 1.0 - smoothstep(0.35, 0.95, length(q * vec2(u_res.x / u_res.y, 1.0)) * 0.95);
  c *= mix(0.55, 1.0, vig);
  c = pow(c, vec3(1.0 / 2.2));
  // dither to kill banding in the dark sky
  float n = fract(sin(dot(gl_FragCoord.xy + fract(u_time) * 17.0, vec2(12.9898, 78.233))) * 43758.5453);
  c += (n - 0.5) / 255.0;
  o = vec4(c, 1.0);
}`;

// ---------------------------------------------------------------- helpers
function compile(gl, type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(s);
    const lines = src.split('\n').map((l, i) => `${i + 1}: ${l}`).join('\n');
    throw new Error('shader compile failed: ' + log + '\n' + lines.slice(0, 4000));
  }
  return s;
}
function program(gl, vs, fs) {
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, vs));
  gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('link failed: ' + gl.getProgramInfoLog(p));
  const u = {};
  const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) {
    const info = gl.getActiveUniform(p, i);
    u[info.name.replace(/\[0\]$/, '')] = gl.getUniformLocation(p, info.name);
  }
  return { p, u };
}

// mulberry32
function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// column-major 4x4 helpers
export function mat4Mul(a, b) {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
    o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
  }
  return o;
}
export function mat4Inv(m) {
  const inv = new Float32Array(16);
  const [a00, a01, a02, a03, a10, a11, a12, a13, a20, a21, a22, a23, a30, a31, a32, a33] = m;
  const b00 = a00 * a11 - a01 * a10, b01 = a00 * a12 - a02 * a10, b02 = a00 * a13 - a03 * a10;
  const b03 = a01 * a12 - a02 * a11, b04 = a01 * a13 - a03 * a11, b05 = a02 * a13 - a03 * a12;
  const b06 = a20 * a31 - a21 * a30, b07 = a20 * a32 - a22 * a30, b08 = a20 * a33 - a23 * a30;
  const b09 = a21 * a32 - a22 * a31, b10 = a21 * a33 - a23 * a31, b11 = a22 * a33 - a23 * a32;
  let det = b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06;
  if (!det) return inv;
  det = 1 / det;
  inv[0] = (a11 * b11 - a12 * b10 + a13 * b09) * det;
  inv[1] = (a02 * b10 - a01 * b11 - a03 * b09) * det;
  inv[2] = (a31 * b05 - a32 * b04 + a33 * b03) * det;
  inv[3] = (a22 * b04 - a21 * b05 - a23 * b03) * det;
  inv[4] = (a12 * b08 - a10 * b11 - a13 * b07) * det;
  inv[5] = (a00 * b11 - a02 * b08 + a03 * b07) * det;
  inv[6] = (a32 * b02 - a30 * b05 - a33 * b01) * det;
  inv[7] = (a20 * b05 - a22 * b02 + a23 * b01) * det;
  inv[8] = (a10 * b10 - a11 * b08 + a13 * b06) * det;
  inv[9] = (a01 * b08 - a00 * b10 - a03 * b06) * det;
  inv[10] = (a30 * b04 - a31 * b02 + a33 * b00) * det;
  inv[11] = (a21 * b02 - a20 * b04 - a23 * b00) * det;
  inv[12] = (a11 * b07 - a10 * b09 - a12 * b06) * det;
  inv[13] = (a00 * b09 - a01 * b07 + a02 * b06) * det;
  inv[14] = (a31 * b01 - a30 * b03 - a32 * b00) * det;
  inv[15] = (a20 * b03 - a21 * b01 + a22 * b00) * det;
  return inv;
}

/** Camera basis + matrices from orbit parameters (sim metres, radians). */
export function cameraMatrices(cam, aspect, fovY) {
  const { targetX, targetY, distance, pitch, yaw } = cam;
  const cp = Math.cos(pitch), sp = Math.sin(pitch), cy = Math.cos(yaw), sy = Math.sin(yaw);
  const eye = [targetX + distance * cp * sy, distance * sp, targetY + distance * cp * cy];
  const f = [-cp * sy, -sp, -cp * cy];             // forward
  const r = [cy, 0, -sy];                          // right
  const u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
  const view = new Float32Array([
    r[0], u[0], -f[0], 0,
    r[1], u[1], -f[1], 0,
    r[2], u[2], -f[2], 0,
    -(r[0] * eye[0] + r[1] * eye[1] + r[2] * eye[2]),
    -(u[0] * eye[0] + u[1] * eye[1] + u[2] * eye[2]),
    (f[0] * eye[0] + f[1] * eye[1] + f[2] * eye[2]), 1,
  ]);
  const near = Math.min(50, Math.max(0.3, distance * 0.004));
  const far = distance * 4 + 60000;
  const t = 1 / Math.tan(fovY / 2);
  const proj = new Float32Array([
    t / aspect, 0, 0, 0,
    0, t, 0, 0,
    0, 0, (far + near) / (near - far), -1,
    0, 0, (2 * far * near) / (near - far), 0,
  ]);
  const vp = mat4Mul(proj, view);
  return { eye, f, r, u, view, proj, vp, invVp: mat4Inv(vp), near, far };
}

// ---------------------------------------------------------------- renderer
export class Renderer {
  constructor(gl, geo, maxAgents) {
    this.gl = gl;
    this.geo = geo;
    this.maxAgents = maxAgents;
    this.fovY = (40 * Math.PI) / 180;
    this.hdr = !!gl.getExtension('EXT_color_buffer_float');
    gl.getExtension('EXT_color_buffer_half_float');
    this.bloomOn = true;
    this.exposure = 1.0;

    this.pSky = program(gl, VS_FULL, FS_SKY);
    this.pGround = program(gl, VS_GROUND, FS_GROUND);
    this.pBld = program(gl, VS_BLD, FS_BLD);
    this.pCar = program(gl, VS_CAR, FS_CAR);
    this.pSpr = program(gl, VS_SPR, FS_SPR);
    this.pBright = program(gl, VS_FULL, FS_BRIGHT);
    this.pDown = program(gl, VS_FULL, FS_DOWN);
    this.pBlur = program(gl, VS_FULL, FS_BLUR);
    this.pComp = program(gl, VS_FULL, FS_COMP);

    // fullscreen triangle
    this.vaoFull = gl.createVertexArray();
    gl.bindVertexArray(this.vaoFull);
    const fb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, fb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);

    this._buildGround();
    this._buildCity();
    this._buildCars();
    this._buildSprites();
    gl.bindVertexArray(null);
    this.w = 0; this.h = 0;
    this.stats = { buildings: this.nBld, beacons: this.beacons.length, drawCalls: 0 };
  }

  _buildGround() {
    const gl = this.gl, { worldW, worldH } = this.geo;
    const E = 40000;
    this.vaoGround = gl.createVertexArray();
    gl.bindVertexArray(this.vaoGround);
    const b = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-E, -E, worldW + E, -E, -E, worldH + E, worldW + E, worldH + E]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  }

  /** Procedural skyline: several lots per city block, tall downtown core. */
  _buildCity() {
    const gl = this.gl, g = this.geo;
    const R = rng(0xC17E5EED);
    const inst = [];
    const beacons = [];
    const cx0 = g.worldW / 2, cy0 = g.worldH / 2;
    const SW = 4.5;                     // sidewalk width
    const RING = 4;                     // outskirts rings beyond the simulated grid
    const addB = (cx, cz, hx, hz, h, base, style) => {
      inst.push(cx, cz, hx, hz, h, R() * 97.0, base, style);
    };
    for (let bj = -RING; bj < g.ny - 1 + RING; bj++) {
      for (let bi = -RING; bi < g.nx - 1 + RING; bi++) {
        const x0 = g.margin + bi * g.dx + g.roadHalf + SW, x1 = g.margin + (bi + 1) * g.dx - g.roadHalf - SW;
        const z0 = g.margin + bj * g.dy + g.roadHalf + SW, z1 = g.margin + (bj + 1) * g.dy - g.roadHalf - SW;
        const outside = bi < 0 || bj < 0 || bi >= g.nx - 1 || bj >= g.ny - 1;
        const ringD = Math.max(bi < 0 ? -bi : bi - (g.nx - 2), bj < 0 ? -bj : bj - (g.ny - 2), 0);
        // downtown factor from an elliptical falloff around the centre
        const mx = (x0 + x1) / 2, mz = (z0 + z1) / 2;
        const ex = (mx - cx0) / (g.worldW * 0.5), ez = (mz - cy0) / (g.worldH * 0.5);
        const dd = Math.sqrt(ex * ex + ez * ez);
        const core = Math.exp(-((dd / 0.33) ** 2));
        const mid = Math.exp(-((dd / 0.75) ** 2));
        // secondary cluster (uptown) for a more organic skyline
        const ux = (mx - g.worldW * 0.78) / (g.worldW * 0.5), uz = (mz - g.worldH * 0.3) / (g.worldH * 0.5);
        const uptown = Math.exp(-((ux * ux + uz * uz) / 0.02));
        const fade = outside ? Math.max(0.3, 1 - ringD * 0.17) : 1;
        // recursive lot split
        const lots = [];
        const split = (ax, az, bx, bz, depth) => {
          const w = bx - ax, d = bz - az;
          const target = 55 + 70 * (1 - core) + (outside ? 30 : 0);
          if ((w < target && d < target) || depth > 6) { lots.push([ax, az, bx, bz]); return; }
          const alley = 3 + R() * 7;
          if (w > d) {
            const s = ax + w * (0.32 + R() * 0.36);
            split(ax, az, s - alley / 2, bz, depth + 1); split(s + alley / 2, az, bx, bz, depth + 1);
          } else {
            const s = az + d * (0.32 + R() * 0.36);
            split(ax, az, bx, s - alley / 2, depth + 1); split(ax, s + alley / 2, bx, bz, depth + 1);
          }
        };
        split(x0, z0, x1, z1, 0);
        for (const [ax, az, bx, bz] of lots) {
          if (R() < 0.07) continue;                         // plazas / parking
          const setback = 1 + R() * 4;
          const hx = Math.max(4, (bx - ax) / 2 - setback), hz = Math.max(4, (bz - az) / 2 - setback);
          const cx = (ax + bx) / 2 + (R() - 0.5) * setback, cz = (az + bz) / 2 + (R() - 0.5) * setback;
          let h = 10 + R() * 22 + mid * (20 + 50 * R());
          const towerP = core * 0.85 + uptown * 0.6 + 0.03;
          if (R() < towerP) h += (80 + 260 * R() ** 1.6) * Math.max(core, uptown * 0.8, 0.35);
          h *= fade;
          const style = R();
          addB(cx, cz, hx, hz, h, 0, style);
          // setback tiers on taller towers
          if (h > 90 && R() < 0.75) {
            const k = 0.55 + R() * 0.25;
            const h2 = h * (0.25 + R() * 0.45);
            addB(cx + (R() - 0.5) * hx * 0.3, cz + (R() - 0.5) * hz * 0.3, hx * k, hz * k, h2, h, style);
            if (h + h2 > 200 && R() < 0.5) addB(cx, cz, hx * k * 0.5, hz * k * 0.5, 10 + R() * 25, h + h2, style);
          }
          const top = (() => { let t = h; for (let i = inst.length - 8; i >= 0 && inst[i] === cx; i -= 8) t = Math.max(t, inst[i + 4] + inst[i + 6]); return t; })();
          const total = inst.length >= 8 ? Math.max(h, inst[inst.length - 8 + 4] + inst[inst.length - 8 + 6]) : h;
          if (total > 95 || (total > 55 && R() < 0.25)) {
            // aviation beacons: one per tall roof (two diagonal corners on very tall ones)
            const cxl = inst[inst.length - 8], czl = inst[inst.length - 7], hxl = inst[inst.length - 6], hzl = inst[inst.length - 5];
            beacons.push([cxl, total + 1.2, czl, R() * 6.28, 0.6 + R() * 0.7]);
            if (total > 200) beacons.push([cxl + hxl * 0.8, total + 1.2, czl + hzl * 0.8, R() * 6.28, 0.6 + R() * 0.7]);
            void top;
          }
        }
      }
    }
    this.nBld = inst.length / 8;
    this.beacons = beacons;

    // unit box without bottom: 5 faces * 2 tris
    const P = [], N = [];
    const face = (n, c) => { for (const i of [0, 1, 2, 0, 2, 3]) { P.push(...c[i]); N.push(...n); } };
    face([1, 0, 0], [[1, 0, -1], [1, 1, -1], [1, 1, 1], [1, 0, 1]]);
    face([-1, 0, 0], [[-1, 0, 1], [-1, 1, 1], [-1, 1, -1], [-1, 0, -1]]);
    face([0, 0, 1], [[1, 0, 1], [1, 1, 1], [-1, 1, 1], [-1, 0, 1]]);
    face([0, 0, -1], [[-1, 0, -1], [-1, 1, -1], [1, 1, -1], [1, 0, -1]]);
    face([0, 1, 0], [[-1, 1, -1], [-1, 1, 1], [1, 1, 1], [1, 1, -1]]);
    this.vaoBld = gl.createVertexArray();
    gl.bindVertexArray(this.vaoBld);
    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    const inter = new Float32Array(P.length * 2);
    for (let i = 0; i < P.length / 3; i++) inter.set([P[i * 3], P[i * 3 + 1], P[i * 3 + 2], N[i * 3], N[i * 3 + 1], N[i * 3 + 2]], i * 6);
    gl.bufferData(gl.ARRAY_BUFFER, inter, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);
    this.bldVerts = P.length / 3;
    const ib = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, ib);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(inst), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.FLOAT, false, 32, 0); gl.vertexAttribDivisor(2, 1);
    gl.enableVertexAttribArray(3); gl.vertexAttribPointer(3, 4, gl.FLOAT, false, 32, 16); gl.vertexAttribDivisor(3, 1);
  }

  _buildCars() {
    const gl = this.gl;
    // unit cube as a 14-vertex triangle strip
    const strip = [
      [-1, 1, 1], [1, 1, 1], [-1, -1, 1], [1, -1, 1], [1, -1, -1], [1, 1, 1], [1, 1, -1],
      [-1, 1, 1], [-1, 1, -1], [-1, -1, 1], [-1, -1, -1], [1, -1, -1], [-1, 1, -1], [1, 1, -1],
    ].flat().map((v) => v * 0.5);
    this.vaoCar = gl.createVertexArray();
    gl.bindVertexArray(this.vaoCar);
    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(strip), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    this.carBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.carBuf);
    gl.bufferData(gl.ARRAY_BUFFER, this.maxAgents * 16, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(1, 1);

    // barriers share the cube mesh with their own small instance buffer
    this.vaoBar = gl.createVertexArray();
    gl.bindVertexArray(this.vaoBar);
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    this.barBuf = gl.createBuffer();
    this.barData = new Float32Array(4 * 2048);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.barBuf);
    gl.bufferData(gl.ARRAY_BUFFER, this.barData.byteLength, gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 0, 0); gl.vertexAttribDivisor(1, 1);
  }

  _buildSprites() {
    const gl = this.gl;
    this.MAX_SPR = 16384;
    this.sprData = new Float32Array(this.MAX_SPR * 12);
    this.vaoSpr = gl.createVertexArray();
    gl.bindVertexArray(this.vaoSpr);
    const qb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, qb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.sprBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.sprBuf);
    gl.bufferData(gl.ARRAY_BUFFER, this.sprData.byteLength, gl.DYNAMIC_DRAW);
    for (let i = 0; i < 3; i++) {
      gl.enableVertexAttribArray(1 + i);
      gl.vertexAttribPointer(1 + i, 4, gl.FLOAT, false, 48, i * 16);
      gl.vertexAttribDivisor(1 + i, 1);
    }
  }

  _tex(w, h, fmt) {
    const gl = this.gl, t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texStorage2D(gl.TEXTURE_2D, 1, fmt, w, h);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const fb = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    return { t, fb, w, h };
  }

  _resize(w, h) {
    if (w === this.w && h === this.h) return;
    const gl = this.gl;
    this.w = w; this.h = h;
    const fmt = this.hdr ? gl.RGBA16F : gl.RGBA8;
    const del = (o) => { if (!o) return; gl.deleteTexture(o.t); gl.deleteFramebuffer(o.fb); };
    del(this.scene); (this.bl || []).forEach((l) => { del(l.a); del(l.b); });
    if (this.msFb) { gl.deleteFramebuffer(this.msFb); gl.deleteRenderbuffer(this.msColor); gl.deleteRenderbuffer(this.msDepth); }
    // multisampled HDR target, resolved into this.scene
    let samples = 0;
    try {
      const s = gl.getInternalformatParameter(gl.RENDERBUFFER, fmt, gl.SAMPLES);
      samples = s && s.length ? Math.min(4, s[0]) : 0;
    } catch (_) { samples = 0; }
    this.samples = samples;
    this.msFb = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.msFb);
    this.msColor = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, this.msColor);
    if (samples) gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, fmt, w, h);
    else gl.renderbufferStorage(gl.RENDERBUFFER, fmt, w, h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, this.msColor);
    this.msDepth = gl.createRenderbuffer();
    gl.bindRenderbuffer(gl.RENDERBUFFER, this.msDepth);
    if (samples) gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.DEPTH_COMPONENT24, w, h);
    else gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, this.msDepth);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('scene framebuffer incomplete');
    this.scene = this._tex(w, h, fmt);
    this.bl = [];
    let bw = w, bh = h;
    for (let i = 0; i < 4; i++) {
      bw = Math.max(1, Math.ceil(bw / 2)); bh = Math.max(1, Math.ceil(bh / 2));
      this.bl.push({ a: this._tex(bw, bh, fmt), b: this._tex(bw, bh, fmt) });
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  _common(prog, M, time) {
    const gl = this.gl, u = prog.u;
    gl.useProgram(prog.p);
    if (u.u_vp) gl.uniformMatrix4fv(u.u_vp, false, M.vp);
    if (u.u_eye) gl.uniform3fv(u.u_eye, M.eye);
    if (u.u_fogCol) gl.uniform3fv(u.u_fogCol, this.fogCol);
    if (u.u_fogDen) gl.uniform1f(u.u_fogDen, this.fogDen);
    if (u.u_time) gl.uniform1f(u.u_time, time);
    if (u.u_pxScale) gl.uniform1f(u.u_pxScale, (2 * Math.tan(this.fovY / 2)) / this.h);
  }

  /**
   * Draw one frame.
   * cam: {targetX, targetY, distance, pitch, yaw}; agents: Float32Array view [x,y,s,h]*n
   * sprites: Float32Array of 12 floats per sprite; barriers: Float32Array of 4 per barrier
   */
  draw(cam, pw, ph, agents, n, nSpr, nBar, time, nXray = 0) {
    const gl = this.gl;
    this._resize(pw, ph);
    const M = cameraMatrices(cam, pw / ph, this.fovY);
    this.lastM = M;
    let calls = 0;
    this.fogCol = [0.020, 0.018, 0.032];
    this.fogDen = 1 / (cam.distance * 3.2 + 9000);

    gl.bindFramebuffer(gl.FRAMEBUFFER, this.msFb);
    gl.viewport(0, 0, pw, ph);
    gl.disable(gl.BLEND);
    gl.disable(gl.DEPTH_TEST);
    gl.depthMask(false);
    // sky
    gl.useProgram(this.pSky.p);
    gl.uniformMatrix4fv(this.pSky.u.u_invVp, false, M.invVp);
    gl.uniform3fv(this.pSky.u.u_eye, M.eye);
    gl.uniform3fv(this.pSky.u.u_fogCol, this.fogCol);
    gl.bindVertexArray(this.vaoFull);
    gl.drawArrays(gl.TRIANGLES, 0, 3); calls++;
    gl.clear(gl.DEPTH_BUFFER_BIT);   // (depth mask is false: cleared below)
    gl.depthMask(true);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);

    // ground
    const g = this.geo;
    this._common(this.pGround, M, time);
    const ug = this.pGround.u;
    gl.uniform4f(ug.u_g0, g.margin, g.dx, g.dy, g.roadHalf);
    gl.uniform4f(ug.u_g1, g.nx - 1, g.ny - 1, g.boxHalf, g.median);
    gl.uniform4f(ug.u_g2, g.laneW, g.lanes, g.worldW, g.worldH);
    gl.bindVertexArray(this.vaoGround);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); calls++;

    // buildings
    gl.enable(gl.CULL_FACE);
    gl.cullFace(gl.BACK);
    this._common(this.pBld, M, time);
    gl.uniform1f(this.pBld.u.u_winGain, 1.0);
    gl.bindVertexArray(this.vaoBld);
    gl.drawArraysInstanced(gl.TRIANGLES, 0, this.bldVerts, this.nBld); calls++;
    gl.disable(gl.CULL_FACE);

    // vehicles: one instanced draw straight from the WASM buffer
    if (n > 0) {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.carBuf);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, agents, 0, n * 4);
      this._common(this.pCar, M, time);
      const uc = this.pCar.u;
      gl.uniform1i(uc.u_kind, 0);
      gl.uniform3f(uc.u_dims, 4.4, 1.85, 1.45);
      gl.uniform1f(uc.u_minPx, 2.0);
      gl.bindVertexArray(this.vaoCar);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 14, n); calls++;
    }
    if (nBar > 0) {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.barBuf);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.barData, 0, nBar * 4);
      this._common(this.pCar, M, time);
      const uc = this.pCar.u;
      gl.uniform1i(uc.u_kind, 1);
      gl.uniform3f(uc.u_dims, g.roadHalf * 2 + 1.5, 1.2, 1.5);
      gl.uniform1f(uc.u_minPx, 0.0);
      gl.bindVertexArray(this.vaoBar);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 14, nBar); calls++;
    }

    // additive sprites
    if (nSpr > 0) {
      gl.bindBuffer(gl.ARRAY_BUFFER, this.sprBuf);
      gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.sprData, 0, nSpr * 12);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE);
      gl.depthMask(false);
      this._common(this.pSpr, M, time);
      gl.uniform3fv(this.pSpr.u.u_camR, M.r);
      gl.uniform3fv(this.pSpr.u.u_camU, M.u);
      gl.bindVertexArray(this.vaoSpr);
      gl.uniform1f(this.pSpr.u.u_xray, 0.0);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nSpr - nXray); calls++;
      if (nXray > 0) {
        // altitude markers (roadblocks): drawn through buildings, fading in with distance.
        // WebGL2 has no baseInstance, so re-point the instance attributes at the tail.
        gl.disable(gl.DEPTH_TEST);
        gl.bindBuffer(gl.ARRAY_BUFFER, this.sprBuf);
        const base = (nSpr - nXray) * 48;
        for (let i = 0; i < 3; i++) gl.vertexAttribPointer(1 + i, 4, gl.FLOAT, false, 48, base + i * 16);
        gl.uniform1f(this.pSpr.u.u_xray, 1.0);
        gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, nXray); calls++;
        for (let i = 0; i < 3; i++) gl.vertexAttribPointer(1 + i, 4, gl.FLOAT, false, 48, i * 16);
        gl.enable(gl.DEPTH_TEST);
      }
      gl.depthMask(true);
      gl.disable(gl.BLEND);
    }
    gl.disable(gl.DEPTH_TEST);

    // resolve MSAA -> scene texture
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.msFb);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.scene.fb);
    gl.blitFramebuffer(0, 0, pw, ph, 0, 0, pw, ph, gl.COLOR_BUFFER_BIT, gl.NEAREST);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null);

    // bloom chain
    gl.bindVertexArray(this.vaoFull);
    const pass = (prog, target, src, setup) => {
      gl.bindFramebuffer(gl.FRAMEBUFFER, target.fb);
      gl.viewport(0, 0, target.w, target.h);
      gl.useProgram(prog.p);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, src.t);
      gl.uniform1i(prog.u.u_tex, 0);
      if (setup) setup(prog.u);
      gl.drawArrays(gl.TRIANGLES, 0, 3); calls++;
    };
    if (this.bloomOn) {
      const L = this.bl;
      pass(this.pBright, L[0].a, this.scene, (u) => { gl.uniform2f(u.u_texel, 1 / pw, 1 / ph); gl.uniform1f(u.u_thresh, 0.9); });
      for (let i = 0; i < L.length; i++) {
        if (i > 0) pass(this.pDown, L[i].a, L[i - 1].a, (u) => gl.uniform2f(u.u_texel, 1 / L[i - 1].a.w, 1 / L[i - 1].a.h));
        pass(this.pBlur, L[i].b, L[i].a, (u) => gl.uniform2f(u.u_dir, 1 / L[i].a.w, 0));
        pass(this.pBlur, L[i].a, L[i].b, (u) => gl.uniform2f(u.u_dir, 0, 1 / L[i].a.h));
      }
    }

    // composite
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, pw, ph);
    const uc = this.pComp.u;
    gl.useProgram(this.pComp.p);
    const texs = [this.scene, ...this.bl.map((l) => l.a)];
    const names = ['u_scene', 'u_b0', 'u_b1', 'u_b2', 'u_b3'];
    texs.forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t.t); gl.uniform1i(uc[names[i]], i); });
    gl.uniform4f(uc.u_bw, 0.55, 0.65, 0.75, 0.9);
    gl.uniform1f(uc.u_bloom, this.bloomOn ? 0.45 : 0.0);
    gl.uniform1f(uc.u_exposure, this.exposure);
    gl.uniform2f(uc.u_res, pw, ph);
    gl.uniform1f(uc.u_time, time);
    gl.drawArrays(gl.TRIANGLES, 0, 3); calls++;
    gl.activeTexture(gl.TEXTURE0);
    gl.bindVertexArray(null);
    this.stats.drawCalls = calls;
    return M;
  }
}
