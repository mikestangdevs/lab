shader_type spatial;
render_mode cull_back;
// Canyon rock: tilted sedimentary strata, desert-varnish streaks on cliffs, dusty ledges, dune ripples, glowing mineral fissures.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float glow_on = 1.0;
uniform float fissures = 1.0;
varying vec3 wpos;
varying vec3 wnorm;
void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnorm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}
float h11(float x) { return fract(sin(x * 91.17) * 43758.5453); }
vec3 strata_col(float idx) {
	float r = h11(idx);
	vec3 c = vec3(0.42, 0.13, 0.07);                       // rust
	c = mix(c, vec3(0.62, 0.30, 0.15), step(0.35, r));     // ochre
	c = mix(c, vec3(0.24, 0.075, 0.06), step(0.6, r));     // maroon
	c = mix(c, vec3(0.74, 0.50, 0.33), step(0.82, r));     // pale sandstone
	c = mix(c, vec3(0.16, 0.06, 0.05), step(0.93, r));     // dark shale
	return c;
}
float tri(vec3 p, vec3 n, float s) {
	vec3 w = pow(abs(n), vec3(4.0)); w /= (w.x + w.y + w.z);
	return texture(noise_tex, p.zy * s).r * w.x + texture(noise_tex, p.xz * s).r * w.y + texture(noise_tex, p.xy * s).r * w.z;
}
void fragment() {
	vec3 n = normalize(wnorm);
	float nlow = texture(noise_tex, wpos.xz * 0.0025).r;
	float nmid = texture(noise_tex, wpos.xz * 0.02 + vec2(0.3)).r;
	float grain = tri(wpos, n, 0.25);
	float grain2 = tri(wpos, n, 0.9);
	// tilted, warped strata
	float hh = wpos.y + (nlow - 0.5) * 10.0 + wpos.x * 0.04 + sin(wpos.z * 0.01) * 3.0;
	float bw = 2.6;
	float idx = floor(hh / bw);
	float fb = fract(hh / bw);
	vec3 rock = mix(strata_col(idx), strata_col(idx + 1.0), smoothstep(0.85, 1.0, fb));
	rock *= 0.95 + 0.05 * sin(hh * 5.0 + grain * 6.0);
	// ledge undercut shadow line at the base of each stratum
	rock *= 1.0 - 0.35 * smoothstep(0.12, 0.0, fb);
	float steep = 1.0 - smoothstep(0.55, 0.8, n.y);
	// desert varnish streaks running down cliffs
	float streak = texture(noise_tex, vec2(wpos.x * 0.025 + wpos.z * 0.025, wpos.y * 0.006)).r;
	rock *= 1.0 - steep * smoothstep(0.5, 0.8, streak) * 0.35;
	rock *= 0.8 + grain * 0.35;
	// dust
	vec2 rp = vec2(wpos.x * 0.8 + wpos.z * 0.35, wpos.z * 0.8 - wpos.x * 0.35);
	float ripple = sin(rp.x * 2.2 + nmid * 9.0) * 0.5 + 0.5;
	vec3 dust = vec3(0.60, 0.29, 0.15) * (0.82 + nmid * 0.3 + ripple * 0.08);
	dust = mix(dust, vec3(0.30, 0.12, 0.07), smoothstep(0.62, 0.8, grain2) * 0.6);  // gravel patches
	float flatness = smoothstep(0.78, 0.92, n.y + (grain - 0.5) * 0.2);
	vec3 col = mix(rock, dust, flatness);
	ALBEDO = col;
	ROUGHNESS = 0.88 - flatness * 0.05;
	SPECULAR = 0.35;
	// fissures (floor only, sparse)
	float fn = texture(noise_tex, wpos.xz * 0.009 + vec2(0.17, 0.61)).r;
	float fn2 = texture(noise_tex, wpos.xz * 0.05 + vec2(0.5, 0.2)).r;
	float crack = smoothstep(0.008, 0.0, abs(fn - 0.5 + (fn2 - 0.5) * 0.1));
	crack *= flatness * (1.0 - smoothstep(1.0, 3.5, wpos.y)) * smoothstep(0.6, 0.68, nlow) * fissures;
	float halo = smoothstep(0.05, 0.0, abs(fn - 0.5 + (fn2 - 0.5) * 0.1)) * flatness * (1.0 - smoothstep(1.0, 3.5, wpos.y)) * smoothstep(0.6, 0.68, nlow) * fissures;
	float pulse = 0.75 + 0.25 * sin(TIME * 1.7 + wpos.x * 0.05);
	ALBEDO = mix(ALBEDO, vec3(0.04, 0.015, 0.01), max(crack, halo * 0.5));
	EMISSION = (vec3(1.0, 0.35, 0.05) * crack * 5.0 + vec3(1.0, 0.18, 0.03) * halo * 0.6) * pulse * glow_on;
}
