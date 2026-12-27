shader_type spatial;
render_mode depth_draw_always, specular_schlick_ggx;
// Thin water in the upper bowls, flowing radially outward to the lip.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear_mipmap;
varying vec3 lp;
void vertex() { lp = VERTEX; }
void fragment() {
	float r = length(lp.xz); vec2 d = lp.xz / max(r, 1e-3);
	float t = TIME * 0.7, p0 = fract(t), p1 = fract(t + 0.5), w = abs(1.0 - 2.0 * p0);
	vec2 a = lp.xz * 1.3 - d * p0 * 0.28, b = lp.xz * 1.3 - d * p1 * 0.28 + 0.4; const float e = 0.012;
	vec4 na = texture(noise_tex, a), nb = texture(noise_tex, b);
	vec2 g = mix(vec2(texture(noise_tex, a + vec2(e, 0)).g - na.g, texture(noise_tex, a + vec2(0, e)).g - na.g), vec2(texture(noise_tex, b + vec2(e, 0)).g - nb.g, texture(noise_tex, b + vec2(0, e)).g - nb.g), w) * 7.0;
	g += d * cos(r * 90.0 - TIME * 12.0) * exp(-r * 3.0) * 0.14;
	vec3 nv = normalize((VIEW_MATRIX * vec4(normalize(vec3(-g.x, 1.0, -g.y)), 0.0)).xyz);
	float f = 0.02 + 0.98 * pow(1.0 - clamp(dot(nv, VIEW), 0.0, 1.0), 5.0);
	EMISSION = textureLod(screen_tex, SCREEN_UV + nv.xy * 0.03, 0.4).rgb * vec3(0.80, 0.88, 0.82) * (1.0 - f);
	ALBEDO = vec3(0.0); ROUGHNESS = 0.05; SPECULAR = 0.5; NORMAL = nv;
}
