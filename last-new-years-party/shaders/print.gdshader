shader_type spatial;
render_mode cull_disabled, diffuse_burley;
// Printed paper, card and foil from the shared atlas: yellowed, water-marked, torn at the edges, with COLOR.r as tear mask.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic;
uniform float age : hint_range(0, 1.5) = 0.8;
uniform float gloss = 0.75;
uniform float sway = 0.0;                                        // hanging decorations stir in the draught
uniform vec3 tint : source_color = vec3(1.0);
varying vec3 wp;
void vertex() {
	vec3 w0 = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float s = TIME * 1.1 + w0.x * 1.3 + w0.z;
	VERTEX += vec3(sin(s), 0.0, cos(s * 0.8)) * sway * COLOR.b; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}
void fragment() {
	vec4 c = texture(atlas, UV); vec4 n = texture(noise_tex, UV * 3.0 + COLOR.a * 5.0), f = texture(noise_tex, UV * 11.0 + COLOR.a);
	if (c.a < 0.5 || COLOR.r + (n.g - 0.5) * 0.8 + (f.g - 0.5) * 0.25 > 0.80) discard;
	vec3 a = c.rgb * tint; float l = dot(a, vec3(0.3, 0.6, 0.1));
	a = mix(a, vec3(l) * vec3(1.05, 0.93, 0.72), 0.45 * age);
	a = mix(a, a * vec3(0.78, 0.66, 0.46), age * 0.8);
	float w = smoothstep(0.50, 0.56, n.r + (n.a - 0.5) * 0.5); a *= mix(vec3(1.0), vec3(0.70, 0.58, 0.42), w * 0.75 * age);
	a *= 1.0 - smoothstep(0.55, 0.9, n.g) * 0.7 * age;
	ALBEDO = a; ROUGHNESS = mix(gloss, 0.95, clamp(age * (0.4 + n.g * 0.5), 0.0, 1.0)); SPECULAR = 0.4; BACKLIGHT = a * 0.35;
	if (!FRONT_FACING) NORMAL = -NORMAL * 1.0;
}
