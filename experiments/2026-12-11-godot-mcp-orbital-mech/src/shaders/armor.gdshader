shader_type spatial;
// Mech / drone armor: object-space triplanar panel lines, rivets, hazard stripes, roughness breakup.
uniform vec4 base_color : source_color = vec4(0.25, 0.26, 0.28, 1.0);
uniform float metallic = 0.75;
uniform float roughness = 0.38;
uniform float panel_scale = 1.4;
uniform vec4 stripe_color : source_color = vec4(0.95, 0.45, 0.08, 1.0);
uniform float stripe = 0.0;
uniform float line_dark = 0.55;
uniform vec4 emit_color : source_color = vec4(0.0);
uniform float emit_lines = 0.0;
varying vec3 lpos;
varying vec3 lnorm;
float h21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void vertex() {
	lpos = VERTEX * vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	lnorm = NORMAL;
}
void fragment() {
	vec3 an = abs(lnorm);
	vec2 uv = an.x > an.y && an.x > an.z ? lpos.zy : (an.y > an.z ? lpos.xz : lpos.xy);
	uv *= panel_scale;
	float row = floor(uv.y);
	vec2 q = vec2(uv.x + row * 0.37, uv.y);
	vec2 cell = floor(q);
	vec2 f = fract(q);
	float edge = min(min(f.x, 1.0 - f.x), min(f.y, 1.0 - f.y));
	float rnd = h21(cell);
	// some panels are split in two
	float split = step(0.7, rnd) * (1.0 - smoothstep(0.0, 0.015, abs(f.x - 0.5)));
	float line = max(1.0 - smoothstep(0.0, 0.018, edge), split);
	vec3 col = base_color.rgb * (0.9 + rnd * 0.18);
	vec2 rc = abs(f - 0.5);
	float rivet = smoothstep(0.02, 0.01, length(rc - vec2(0.46)));
	float hz = step(0.5, fract((uv.x + uv.y) * 1.5)) * stripe * step(rnd, 0.45);
	col = mix(col, stripe_color.rgb, hz);
	col *= 1.0 - line * line_dark;
	col += rivet * 0.06;
	ALBEDO = col;
	METALLIC = metallic;
	ROUGHNESS = clamp(roughness + (rnd - 0.5) * 0.22 + line * 0.3, 0.05, 1.0);
	EMISSION = emit_color.rgb * emit_lines * split * step(0.85, rnd) * 4.0;
}
