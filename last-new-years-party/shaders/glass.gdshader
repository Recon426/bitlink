shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, specular_schlick_ggx;
// Filthy window glass: fresnel, dust film, dried rain runs. Unshaded refraction is skipped to keep overdraw cheap.
#include "res://shaders/lib.gdshaderinc"
uniform vec3 tint : source_color = vec3(0.62, 0.70, 0.66);
uniform float film : hint_range(0, 1) = 0.45;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 q = vec2(wp.x + wp.z, wp.y);
	vec4 n = texture(noise_tex, q * 0.6), r = texture(noise_tex, q * vec2(2.4, 0.12));
	float d = clamp(film * (0.35 + n.r * 0.8 + (r.g - 0.4) * 1.1), 0.0, 1.0);
	float f = pow(1.0 - abs(dot(NORMAL, VIEW)), 4.0);
	ALBEDO = mix(tint * 0.25, vec3(0.50, 0.47, 0.40), d);
	ALPHA = clamp(0.10 + d * 0.62 + f * 0.5, 0.0, 0.92);
	ROUGHNESS = mix(0.05, 0.7, d); SPECULAR = 0.6; METALLIC = 0.0;
}
