shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 color : source_color = vec4(0.5, 0.9, 1.0, 1.0);
uniform float intensity = 4.0;
uniform float core_pow = 2.0;
uniform float fade = 1.0;
uniform float scroll = 0.0;
void fragment(){
	float f = abs(dot(normalize(NORMAL), normalize(VIEW)));
	float c = pow(f, core_pow);
	float s = 0.85 + 0.15 * sin(UV.y * 60.0 - TIME * scroll);
	ALBEDO = (color.rgb * (0.25 + c) + vec3(1.0) * c * c * c * 0.8) * intensity * s;
	ALPHA = clamp(c * fade, 0.0, 1.0);
}
