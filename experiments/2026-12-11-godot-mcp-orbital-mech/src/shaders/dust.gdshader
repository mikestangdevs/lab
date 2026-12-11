shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
uniform vec4 color : source_color = vec4(0.7, 0.32, 0.18, 1.0);
uniform float opacity = 0.35;
void vertex(){
	mat4 mw = mat4(normalize(INV_VIEW_MATRIX[0]), normalize(INV_VIEW_MATRIX[1]), normalize(INV_VIEW_MATRIX[2]), MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = VIEW_MATRIX * mw;
	MODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, length(MODEL_MATRIX[2].xyz), 0.0), vec4(0.0, 0.0, 0.0, 1.0));
}
void fragment(){
	vec2 p = UV * 2.0 - 1.0;
	float d = 1.0 - clamp(length(p), 0.0, 1.0);
	float a = d * d * COLOR.a * opacity;
	// soft depth fade near surfaces
	ALBEDO = color.rgb * COLOR.rgb;
	ALPHA = clamp(a, 0.0, 1.0);
}
