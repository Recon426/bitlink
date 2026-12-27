// Layered PBR surface: base coat, a second material exposed by damage (height-based blend), then dirt and moss.
// COLOR.r damage, COLOR.g moisture/moss, COLOR.b grime, COLOR.a per-piece random.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D base_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D under_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D under_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D moss_a : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D moss_n : repeat_enable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 under_tint : source_color = vec3(1.0);
uniform float base_scale = 1.0;
uniform float under_scale = 1.0;
uniform float wear : hint_range(0, 2) = 0.0;          // how readily the second layer shows
uniform float edge_wear : hint_range(0, 2) = 0.0;
uniform float moss : hint_range(0, 2) = 0.0;
uniform float dirt : hint_range(0, 2) = 0.4;
uniform float variation : hint_range(0, 1) = 0.18;
uniform float rough_mul = 1.0;
uniform float metal : hint_range(0, 1) = 0.0;
uniform float under_metal : hint_range(0, 1) = 0.0;
uniform float normal_strength = 1.0;
uniform float specular = 0.45;
varying vec3 wp;
varying vec3 wn;

#ifndef CUSTOM_VERTEX
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}
#endif

#ifdef TRIPLANAR
void layer(sampler2D ta, sampler2D tn, float sc, vec3 N, vec2 uv_in, out vec4 a, out vec4 n, out vec3 nn) {
	vec3 w = tri_weights(N);
	vec2 ux = wp.zy * sc, uy = wp.xz * sc, uz = wp.xy * sc;
	a = texture(ta, ux) * w.x + texture(ta, uy) * w.y + texture(ta, uz) * w.z;
	vec4 nx = texture(tn, ux), ny = texture(tn, uy), nz = texture(tn, uz);
	n = nx * w.x + ny * w.y + nz * w.z;
	vec2 ex = nx.xy * 2.0 - 1.0, ey = ny.xy * 2.0 - 1.0, ez = nz.xy * 2.0 - 1.0;
	nn = normalize(N + normal_strength * (vec3(0.0, -ex.y, ex.x) * w.x + vec3(ey.x, 0.0, -ey.y) * w.y + vec3(ez.x, -ez.y, 0.0) * w.z));
}
#else
void layer(sampler2D ta, sampler2D tn, float sc, vec3 N, vec2 uv_in, out vec4 a, out vec4 n, out vec3 nn) {
	vec2 uv = uv_in * sc;
	a = texture(ta, uv); n = texture(tn, uv);
	nn = perturb(N, wp, uv, n.xy, normal_strength);
}
#endif

void surface(vec2 uv_in, vec4 col, bool front, out vec3 alb, out vec3 nrm, out float rough, out float ao, out float met, out float keep) {
	vec3 N = normalize(wn) * (front ? 1.0 : -1.0);
	vec4 ns = texture(noise_tex, wp.xz * 0.31 + wp.y * vec2(0.23, 0.29));
	vec4 nl = texture(noise_tex, wp.xz * 0.043 + wp.y * vec2(0.061, 0.037));
	vec4 a, n; vec3 nn;
	layer(base_a, base_n, base_scale, N, uv_in, a, n, nn);
	alb = a.rgb * tint; rough = n.b * rough_mul; ao = n.a; met = metal; nrm = nn; keep = 1.0;
	alb *= 1.0 + (col.a - 0.5) * 2.0 * variation + (nl.r - 0.5) * variation;

	if (wear > 0.0 || edge_wear > 0.0) {
		float curv = length(fwidth(N)) / max(length(fwidth(wp)), 1e-5);
		float edge = smoothstep(25.0, 160.0, curv) * edge_wear;
		float d = col.r * wear + (ns.g - 0.5) * 0.9 * min(wear, 1.0) + (ns.b - 0.5) * 0.35 + edge * (0.35 + ns.r) - 0.32;
		vec4 a2, n2; vec3 nn2;
		layer(under_a, under_n, under_scale, N, uv_in, a2, n2, nn2);
		float m = smoothstep(0.0, 0.07, d - (a.a - 0.5) * 0.45);
		float lip = m * (1.0 - smoothstep(0.07, 0.24, d - (a.a - 0.5) * 0.45)); // shadowed edge beneath the coat
		alb = mix(alb, a2.rgb * under_tint * (1.0 - 0.45 * lip), m);
		nrm = normalize(mix(nrm, nn2, m));
		rough = mix(rough, n2.b, m); ao = mix(ao, n2.a, m); met = mix(met, under_metal, m);
	}
	float up = clamp(N.y, 0.0, 1.0);
	float g = clamp((col.b * 0.6 + up * 0.35 + (1.0 - ao) * 0.9 + (ns.r - 0.5) * 1.1) * dirt, 0.0, 0.85);
	alb = mix(alb, alb * vec3(0.42, 0.35, 0.26) + vec3(0.012, 0.009, 0.005), g);
	rough = mix(rough, 0.95, g); met *= 1.0 - g * 0.8;
	if (moss > 0.0) {
		vec2 mt = wp.xz * 0.9, ms = (abs(N.x) > abs(N.z) ? wp.zy : wp.xy) * vec2(0.9, -0.9);
		float side = smoothstep(0.45, 0.60, 1.0 - abs(N.y));
		vec4 ma = mix(texture(moss_a, mt), texture(moss_a, ms), side), mn = mix(texture(moss_n, mt), texture(moss_n, ms), side);
		float mm = col.g * moss * 1.1 + up * 0.25 * moss + (nl.g - 0.5) * 1.3 + (ns.g - 0.5) * 0.7 + (1.0 - a.a) * 0.35 - 0.78;
		float mk = smoothstep(0.0, 0.14, mm - (1.0 - ma.a) * 0.25);
		alb = mix(alb, ma.rgb * mix(vec3(0.62, 0.60, 0.62), vec3(1.0, 0.92, 0.95), nl.r), mk);
		vec2 mx = mn.xy * 2.0 - 1.0;
		nrm = normalize(mix(nrm, normalize(N + vec3(mx.x, 0.0, -mx.y) * 0.8), mk));
		rough = mix(rough, 0.96, mk); ao = mix(ao, mn.a, mk); met *= 1.0 - mk;
	}
}
