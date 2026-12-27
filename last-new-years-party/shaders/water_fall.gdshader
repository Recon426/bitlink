shader_type spatial;
render_mode cull_disabled, depth_draw_never, specular_schlick_ggx, shadows_disabled;
// Falling sheets: streaks accelerate downwards and break up near the bottom.
#include "res://shaders/lib.gdshaderinc"
void vertex() { VERTEX += NORMAL * (sin(UV.y * 26.0 - TIME * 15.0 + COLOR.a * 40.0) * 0.004 * smoothstep(0.05, 0.5, UV.y)); }
void fragment() {
	float v = UV.y, s = sqrt(max(v, 0.0) + 0.05);
	vec4 a = texture(noise_tex, vec2(UV.x * 0.33 + COLOR.a * 5.0, s * 0.42 - TIME * 0.85));
	vec4 b = texture(noise_tex, vec2(UV.x * 0.75 + COLOR.a * 2.0, s * 0.90 - TIME * 1.35));
	float n = a.g * 0.6 + b.r * 0.55;
	float edge = smoothstep(0.0, 0.22, UV.x) * smoothstep(1.0, 0.78, UV.x);
	float brk = smoothstep(0.35, 1.0, v);
	float al = smoothstep(0.36 + brk * 0.20, 0.80, n + (edge - 0.6) * 0.35) * mix(0.34, 0.66, brk) * smoothstep(0.0, 0.10, edge + 0.03);
	float white = smoothstep(0.52, 0.86, n + brk * 0.16);
	vec3 nv = normalize(NORMAL + vec3((a.g - 0.5) * 1.3, (b.g - 0.5) * 0.9, 0.0)); if (!FRONT_FACING) nv = -nv;
	float f = pow(1.0 - abs(dot(nv, VIEW)), 3.0);
	ALBEDO = mix(vec3(0.36, 0.43, 0.41), vec3(0.72, 0.77, 0.77), white * 0.85); ALPHA = clamp(al + f * 0.18 * edge, 0.0, 0.92);
	ROUGHNESS = mix(0.08, 0.5, white); SPECULAR = 0.6; NORMAL = nv; BACKLIGHT = vec3(0.35, 0.40, 0.38);
}
