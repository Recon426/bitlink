shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Scanned library asset under 25 years of dust, damp and moss. base_a alpha carries metallic.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D base_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_a : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_n : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform float dust = 0.8;
uniform float moss = 0.12;
varying vec3 wp;
varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
void fragment() {
	vec4 a = texture(base_a, UV), n = texture(base_n, UV);
	vec3 N = normalize(wn) * (FRONT_FACING ? 1.0 : -1.0);
	vec3 nrm = perturb(N, wp, UV, n.xy, 1.0);
	vec4 s = texture(noise_tex, wp.xz * 0.45 + wp.y * vec2(0.31, 0.37)), l = texture(noise_tex, wp.xz * 0.11 + wp.y * 0.13);
	vec3 alb = a.rgb * tint;
	alb = mix(alb, vec3(dot(alb, vec3(0.3, 0.6, 0.1))) * vec3(1.08, 1.0, 0.86), 0.25 * min(dust, 1.0));     // sun-faded
	float st = smoothstep(0.46, 0.72, s.r * 0.6 + l.g * 0.55); alb *= mix(vec3(1.0), vec3(0.46, 0.38, 0.28), st * 0.75);
	float up = smoothstep(0.15, 0.95, nrm.y);
	float d = clamp((up * (0.55 + 0.5 * s.g) + (1.0 - n.a) * 0.8 + (s.b - 0.5) * 0.25) * dust, 0.0, 0.88);
	alb = mix(alb, vec3(0.235, 0.205, 0.165) * (0.75 + 0.5 * s.r), d);
	float rough = mix(max(n.b, 0.25), 0.96, clamp(d + st * 0.5, 0.0, 1.0)), met = a.a * (1.0 - clamp(d * 1.2 + st * 0.6, 0.0, 1.0)), ao = n.a;
	if (moss > 0.0) {
		vec2 mu = abs(N.y) > 0.5 ? wp.xz * 0.9 : vec2(wp.x + wp.z, wp.y) * 0.9;
		vec4 m = texture(moss_a, mu), mn = texture(moss_n, mu);
		float k = smoothstep(0.0, 0.16, up * 0.42 * moss + (l.r - 0.5) * 1.1 + (s.g - 0.5) * 0.7 + (1.0 - n.a) * 0.3 - 0.62 + moss * 0.30 - (1.0 - m.a) * 0.2);
		alb = mix(alb, m.rgb * mix(vec3(0.62, 0.60, 0.62), vec3(1.0, 0.92, 0.95), l.r), k); rough = mix(rough, 0.96, k); met *= 1.0 - k; ao = mix(ao, mn.a, k);
		vec2 q = mn.xy * 2.0 - 1.0; nrm = normalize(mix(nrm, normalize(N + vec3(q.x, 0.0, -q.y) * 0.8), k));
	}
	ALBEDO = alb; ROUGHNESS = rough; METALLIC = met; AO = ao; AO_LIGHT_AFFECT = 0.3; SPECULAR = 0.4;
	NORMAL = normalize((VIEW_MATRIX * vec4(nrm, 0.0)).xyz);
}
