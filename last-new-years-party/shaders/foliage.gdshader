shader_type spatial;
render_mode cull_disabled, diffuse_burley;
// Alpha-masked foliage cards. COLOR: r flutter, g crown occlusion, b phase, a hue. Normals are pre-bent outward in Blender.
#include "res://shaders/lib.gdshaderinc"
#include "res://shaders/wind.gdshaderinc"
uniform sampler2D leaf_a : source_color, repeat_disable, filter_linear_mipmap_anisotropic;
uniform sampler2D leaf_n : repeat_disable, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(1.0);
uniform float sway = 0.012;         // displacement per metre of height
uniform float flutter = 0.018;
uniform float cutoff = 0.42;
uniform float ivy = 0.0;            // wall growth: no trunk sway
varying float vary;
varying vec3 wpos;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vary = fract(sin(dot(floor(o.xz * 7.0), vec2(12.98, 78.23))) * 43758.5);
	float h = max(w.y - o.y, 0.0);
	w += wind_offset(w, mix(h * h * sway * 0.12, 0.0, ivy), flutter * COLOR.r, COLOR.b);
	wpos = w; VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}
void fragment() {
	vec4 a = texture(leaf_a, UV), n = texture(leaf_n, UV);
	// keep coverage stable in distant mips
	vec2 px = UV * vec2(textureSize(leaf_a, 0)); float lod = 0.5 * log2(max(dot(dFdx(px), dFdx(px)), dot(dFdy(px), dFdy(px))));
	ALPHA = clamp(a.a * (1.0 + max(lod, 0.0) * 0.14), 0.0, 1.0); ALPHA_SCISSOR_THRESHOLD = cutoff;
	float big = texture(noise_tex, wpos.xz * 0.05 + wpos.y * 0.04).a;
	vec3 c = a.rgb * tint * mix(vec3(0.78, 0.86, 0.72), vec3(1.18, 1.06, 0.80), clamp(COLOR.a * 0.55 + vary * 0.35 + (big - 0.5) * 0.6, 0.0, 1.0));
	float occ = mix(0.42, 1.12, COLOR.g);
	ALBEDO = c * occ; AO = COLOR.g * n.a; AO_LIGHT_AFFECT = 0.25;
	ROUGHNESS = 0.62; SPECULAR = 0.22;
	BACKLIGHT = c * vec3(0.95, 1.05, 0.40) * mix(0.5, 1.15, COLOR.g);
	vec3 nrm = NORMAL; vec2 q = (n.xy * 2.0 - 1.0) * 0.5; NORMAL = normalize(nrm + vec3(q, 0.0));
}
