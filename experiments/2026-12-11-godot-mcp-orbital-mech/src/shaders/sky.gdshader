shader_type sky;
uniform vec3 planet_dir = vec3(-0.45, 0.26, -0.85);
uniform float planet_size = 0.25;
uniform vec3 moon1_dir = vec3(0.16, 0.34, -0.93);
uniform vec3 moon2_dir = vec3(0.27, 0.27, -0.92);

float vn2(vec2 x) {
	vec2 i = floor(x); vec2 f = fract(x); f = f * f * (3.0 - 2.0 * f);
	float a = fract(sin(dot(i, vec2(127.1, 311.7))) * 43758.55);
	float b = fract(sin(dot(i + vec2(1, 0), vec2(127.1, 311.7))) * 43758.55);
	float c = fract(sin(dot(i + vec2(0, 1), vec2(127.1, 311.7))) * 43758.55);
	float d = fract(sin(dot(i + vec2(1, 1), vec2(127.1, 311.7))) * 43758.55);
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
float hash(vec3 p){ p = fract(p*0.3183099 + 0.1); p *= 17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }

vec3 disc_basis_uv(vec3 d, vec3 c, float size, out float facing, out vec3 r, out vec3 u){
	r = normalize(cross(c, vec3(0.0,1.0,0.0)));
	u = cross(r, c);
	facing = dot(d, c);
	return vec3(dot(d, r)/size, dot(d, u)/size, 0.0);
}

void sky(){
	vec3 d = normalize(EYEDIR);
	float y = d.y;
	vec3 sun = normalize(LIGHT0_DIRECTION);
	vec3 horizon = vec3(0.85, 0.32, 0.14);
	vec3 mid = vec3(0.34, 0.10, 0.14);
	vec3 zenith = vec3(0.025, 0.025, 0.07);
	float t = max(y, 0.0);
	vec3 col = mix(horizon, mid, smoothstep(0.0, 0.16, t));
	col = mix(col, zenith, smoothstep(0.12, 0.65, t));
	float sd = max(dot(d, sun), 0.0);
	col += vec3(1.0, 0.45, 0.15) * pow(sd, 6.0) * 0.5 * (1.0 - smoothstep(0.0, 0.5, t));
	col += vec3(1.0, 0.7, 0.4) * pow(sd, 60.0) * 0.8;
	col += vec3(1.0, 0.9, 0.75) * smoothstep(0.9993, 0.9996, sd) * 30.0;
	if (y < 0.0) { col = mix(horizon * 0.55, vec3(0.12, 0.04, 0.03), smoothstep(0.0, -0.2, y)); }
	// stars
	vec3 sp = floor(d * 380.0);
	float st = hash(sp);
	col += vec3(0.8, 0.85, 1.0) * step(0.9985, st) * smoothstep(0.12, 0.5, y) * 2.0;
	// high cirrus streaks lit by the low sun
	if (y > 0.02) {
		vec2 cuv = d.xz / (y + 0.08);
		float cl = vn2(cuv * vec2(1.2, 5.0) + vec2(3.0, 0.0)) * 0.6 + vn2(cuv * vec2(3.0, 11.0)) * 0.4;
		cl = smoothstep(0.55, 0.85, cl) * smoothstep(0.02, 0.15, y) * (1.0 - smoothstep(0.35, 0.7, y));
		vec3 cc = mix(vec3(0.45, 0.2, 0.3), vec3(1.0, 0.55, 0.3), pow(sd, 3.0));
		col = mix(col, cc, cl * 0.45);
	}
	// moons (behind planet)
	for (int i = 0; i < 2; i++) {
		vec3 md = normalize(i == 0 ? moon1_dir : moon2_dir);
		float ms = i == 0 ? 0.042 : 0.024;
		float f; vec3 r; vec3 u;
		vec3 uv = disc_basis_uv(d, md, ms, f, r, u);
		float rr = dot(uv.xy, uv.xy);
		if (f > 0.0 && rr < 1.0) {
			vec3 n = normalize(uv.x * r + uv.y * u - md * sqrt(1.0 - rr));
			float lit = max(dot(n, sun), 0.0);
			vec3 mc = (i == 0 ? vec3(0.78, 0.72, 0.68) : vec3(0.62, 0.78, 0.9));
			float crater = vn2(uv.xy * 4.0 + float(i) * 7.0) * 0.5 + vn2(uv.xy * 11.0) * 0.5;
			mc *= 0.75 + crater * 0.4;
			col = mc * (smoothstep(-0.05, 0.3, lit) * 1.5 + 0.04) + vec3(0.03, 0.015, 0.03);
		}
		col += (i == 0 ? vec3(0.4,0.35,0.3) : vec3(0.2,0.3,0.4)) * pow(max(dot(d, md), 0.0), 3000.0) * 0.6;
	}
	// ringed planet
	vec3 pd = normalize(planet_dir);
	float f; vec3 r; vec3 u;
	vec3 uv = disc_basis_uv(d, pd, planet_size, f, r, u);
	if (f > 0.0) {
		float ca = cos(0.38); float sa = sin(0.38);
		vec2 ruv = vec2(ca * uv.x - sa * uv.y, sa * uv.x + ca * uv.y);
		float rr_ring = length(vec2(ruv.x, ruv.y / 0.24));
		float ring = smoothstep(1.35, 1.40, rr_ring) * (1.0 - smoothstep(2.35, 2.45, rr_ring));
		float bands = 0.55 + 0.45 * sin(rr_ring * 38.0) * sin(rr_ring * 11.0 + 1.0);
		ring *= bands * (1.0 - smoothstep(1.95, 2.0, rr_ring) * (1.0 - smoothstep(2.0, 2.06, rr_ring)) * 0.8);
		vec3 ring_col = vec3(1.0, 0.78, 0.55) * ring * 0.7;
		float rr = dot(uv.xy, uv.xy);
		// back ring
		bool front = ruv.y < 0.0;
		if (!front) col = mix(col, ring_col, clamp(ring, 0.0, 0.9));
		// atmosphere glow
		float pr = sqrt(rr);
		col += vec3(0.9, 0.4, 0.3) * smoothstep(1.12, 1.0, pr) * smoothstep(0.9, 1.0, pr) * 0.6;
		if (rr < 1.0) {
			vec3 n = normalize(uv.x * r + uv.y * u - pd * sqrt(1.0 - rr));
			float lit = dot(n, sun);
			float lat = dot(n, normalize(u * ca + r * sa));
			float band = sin(lat * 22.0 + sin(lat * 7.0) * 2.0) * 0.5 + 0.5;
			vec3 pc = mix(vec3(0.55, 0.32, 0.25), vec3(0.85, 0.62, 0.42), band);
			float term = smoothstep(-0.15, 0.35, lit);
			float rim = pow(1.0 - sqrt(1.0 - rr), 2.0);
			col = pc * (term * 1.25 + 0.035) + vec3(1.0, 0.5, 0.3) * rim * term * 0.8 + vec3(0.05,0.03,0.06) * rim;
			// ring shadow band
			col *= 1.0 - 0.6 * smoothstep(0.06, 0.0, abs(ruv.y + 0.12 - ruv.x * 0.05)) * step(abs(ruv.x), 0.9);
		}
		if (front) col = mix(col, ring_col, clamp(ring, 0.0, 0.9));
	}
	COLOR = col;
}
