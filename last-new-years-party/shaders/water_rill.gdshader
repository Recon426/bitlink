shader_type spatial;
render_mode depth_draw_always, specular_schlick_ggx;
// Spring channel: UV.y runs downstream.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear_mipmap;
void fragment() {
	float t = TIME * 0.9, p0 = fract(t), p1 = fract(t + 0.5), w = abs(1.0 - 2.0 * p0); vec2 q = vec2(UV.x * 0.22, UV.y * 0.55), f = vec2(0.0, 0.20); const float e = 0.012;
	vec2 a = q - f * p0, b = q - f * p1 + 0.41; vec4 na = texture(noise_tex, a), nb = texture(noise_tex, b);
	vec2 g = mix(vec2(texture(noise_tex, a + vec2(e, 0)).g - na.g, texture(noise_tex, a + vec2(0, e)).g - na.g), vec2(texture(noise_tex, b + vec2(e, 0)).g - nb.g, texture(noise_tex, b + vec2(0, e)).g - nb.g), w) * 9.0;
	vec3 nv = normalize(NORMAL + (VIEW_MATRIX * vec4(-g.x, 0.0, -g.y, 0.0)).xyz);
	float fr = 0.02 + 0.98 * pow(1.0 - clamp(dot(nv, VIEW), 0.0, 1.0), 5.0), foam = smoothstep(0.66, 0.82, mix(na.r, nb.r, w) + smoothstep(0.32, 0.5, abs(UV.x - 0.5)) * 0.10) * 0.6;
	EMISSION = textureLod(screen_tex, SCREEN_UV + nv.xy * 0.02, 0.5).rgb * vec3(0.72, 0.82, 0.74) * (1.0 - fr) * (1.0 - foam);
	ALBEDO = vec3(0.75, 0.8, 0.77) * foam; ROUGHNESS = mix(0.06, 0.7, foam); SPECULAR = 0.5; NORMAL = nv;
}
