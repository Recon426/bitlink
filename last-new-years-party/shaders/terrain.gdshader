shader_type spatial;
render_mode diffuse_burley;
// Vertex-painted, height-blended ground. COLOR: r leaf litter, g moss/moisture, b mud.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D soil_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D soil_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D leaf_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D leaf_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_n : repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 wp;
varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
vec4 mixrot(sampler2D t, vec2 u, float k) { return mix(texture(t, u), texture(t, vec2(u.y, -u.x) * 0.61 + 0.37), k); }   // hides tiling
void fragment() {
	vec2 u = wp.xz * 0.42; vec4 big = texture(noise_tex, wp.xz * 0.021), mid = texture(noise_tex, wp.xz * 0.12);
	float k = smoothstep(0.40, 0.60, big.g);
	vec4 s = mixrot(soil_a, u, k), l = mixrot(leaf_a, u * 1.15 + 0.3, k), m = mixrot(moss_a, u * 1.4, k);
	vec4 sn = texture(soil_n, u), ln = texture(leaf_n, u * 1.15 + 0.3), mn = texture(moss_n, u * 1.4);
	float mud = COLOR.b;
	float wl = clamp(COLOR.r * 1.25 + (mid.r - 0.5) * 1.4 - mud * 0.8, 0.0, 1.0), wm = clamp(COLOR.g * 1.1 + (mid.g - 0.5) * 1.6 - 0.30, 0.0, 1.0);
	float hs = s.a * 0.5 + 0.45, hl = l.a * 0.5 + wl * 1.0, hm = m.a * 0.5 + wm * 0.95;
	float top = max(hs, max(hl, hm)) - 0.16; vec3 w = max(vec3(hs, hl, hm) - top, 0.0); w /= w.x + w.y + w.z;
	vec3 a = s.rgb * mix(vec3(0.42, 0.40, 0.33), vec3(0.34, 0.40, 0.20), smoothstep(0.35, 0.65, mid.a)) * w.x + l.rgb * vec3(0.52, 0.48, 0.42) * w.y + m.rgb * vec3(0.85, 0.85, 0.70) * w.z;
	vec4 n = sn * w.x + ln * w.y + mn * w.z;
	float far = smoothstep(26.0, 60.0, length(VERTEX)); a = mix(a, vec3(0.075, 0.092, 0.036) * (0.6 + 0.8 * big.b), far * 0.75);      // meadow colour once the blades have faded out
	a = mix(a, a * vec3(0.50, 0.44, 0.38), mud); a *= 0.72 + 0.56 * mid.b;
	ALBEDO = a; ROUGHNESS = mix(clamp(n.b, 0.6, 1.0), 0.42, mud * 0.6); AO = n.a; AO_LIGHT_AFFECT = 0.4; SPECULAR = 0.3;
	NORMAL = normalize((VIEW_MATRIX * vec4(perturb(normalize(wn), wp, u, n.xy, 1.25), 0.0)).xyz);
}
