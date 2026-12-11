shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform vec4 color : source_color = vec4(0.5, 0.9, 1.0, 1.0);
uniform float intensity = 3.0;
uniform float fade = 1.0;
uniform float width = 0.06;
uniform float fill = 0.15;
void fragment(){
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float ring = smoothstep(width, 0.0, abs(r - 0.92));
	float inner = smoothstep(0.92, 0.2, r) * fill * smoothstep(0.0, 0.6, r);
	float a = (ring + inner) * fade * step(r, 1.0);
	ALBEDO = color.rgb * intensity * (1.0 + ring);
	ALPHA = clamp(a, 0.0, 1.0);
}
