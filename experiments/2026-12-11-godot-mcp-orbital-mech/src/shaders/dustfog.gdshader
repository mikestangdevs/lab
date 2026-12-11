shader_type fog;
// Drifting dust banks for volumetric fog (Forward+ only).
uniform float density = 0.05;
uniform vec3 wind = vec3(5.0, 0.0, 1.8);
uniform vec4 albedo : source_color = vec4(0.75, 0.45, 0.35, 1.0);
uniform vec4 emission : source_color = vec4(0.05, 0.015, 0.01, 1.0);
float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float vnoise(vec3 x) {
	vec3 i = floor(x); vec3 f = fract(x); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
	           mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
void fog() {
	vec3 p = WORLD_POSITION - wind * TIME;
	float n = vnoise(p * vec3(0.022, 0.06, 0.022)) * 0.6 + vnoise(p * 0.08) * 0.3 + vnoise(p * 0.22) * 0.1;
	float hf = 1.0 - smoothstep(0.0, 1.0, UVW.y);
	float edge = smoothstep(0.0, 0.1, UVW.x) * smoothstep(1.0, 0.9, UVW.x) * smoothstep(0.0, 0.1, UVW.z) * smoothstep(1.0, 0.9, UVW.z);
	DENSITY = density * smoothstep(0.38, 0.72, n) * hf * hf * edge;
	ALBEDO = albedo.rgb;
	EMISSION = emission.rgb;
}
