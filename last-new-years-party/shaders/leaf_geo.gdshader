shader_type spatial;
render_mode cull_disabled, diffuse_burley;
// Modelled plants (ferns, weeds, shrubs, flowers): wind, translucency, per-instance colour drift.
#include "res://shaders/lib.gdshaderinc"
#include "res://shaders/wind.gdshaderinc"
uniform sampler2D base_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color = vec3(1.0);
uniform float bend = 0.10;
varying float vary;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vary = fract(sin(dot(floor(o.xz * 13.0), vec2(12.98, 78.23))) * 43758.5);
	float h = max(w.y - o.y, 0.0);
	w += wind_offset(w, h * h * bend * 2.0, 0.006 * min(h * 3.0, 1.0), vary);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}
void fragment() {
	vec4 a = texture(base_a, UV), n = texture(base_n, UV);
	vec3 alb = a.rgb * tint * mix(vec3(0.74, 0.80, 0.70), vec3(1.12, 1.04, 0.84), vary);
	ALBEDO = alb; ROUGHNESS = clamp(n.b, 0.4, 1.0); AO = n.a; SPECULAR = 0.25; NORMAL_MAP = vec3(n.xy, 1.0); NORMAL_MAP_DEPTH = 0.7;
	BACKLIGHT = alb * vec3(0.75, 0.85, 0.35);
}
