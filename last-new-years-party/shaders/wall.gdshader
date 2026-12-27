shader_type spatial;
render_mode cull_disabled, diffuse_burley;
// Drywall skin: paper or paint -> bare plaster -> ragged hole revealing the framing behind it.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D base_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D under_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D under_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color = vec3(1.0);
uniform float base_scale = 0.8;
uniform float peel = 0.52;
uniform float hole = 0.86;
uniform float paper : hint_range(0, 1) = 0.0;   // 1: wallpaper tears in vertical strips
varying vec3 wp;
varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
void fragment() {
	vec3 N = normalize(wn) * (FRONT_FACING ? 1.0 : -1.0);
	vec2 q = UV + vec2(wp.y * 0.0, floor(wp.x * 0.1) * 0.37);
	vec4 n1 = texture(noise_tex, q * vec2(0.21, mix(0.21, 0.07, paper)) + 0.13);
	vec4 n2 = texture(noise_tex, q * vec2(0.9, mix(0.9, 0.45, paper)));
	float d = COLOR.r + (n1.r - 0.5) * 0.75 + (n1.g - 0.5) * 0.35 + (n2.g - 0.5) * 0.3;
	float h = COLOR.r + (n1.a - 0.5) * 0.5 + (n1.g - 0.5) * 0.45 + (n2.b - 0.5) * 0.10;
	if (h > hole) discard;
	vec4 a = texture(base_a, UV * base_scale), n = texture(base_n, UV * base_scale);
	vec4 a2 = texture(under_a, UV * 0.45), nn2 = texture(under_n, UV * 0.45);
	float p = d - (a.a - 0.5) * 0.12;
	float m = smoothstep(peel, peel + 0.012, p);
	float curl = smoothstep(peel - 0.05, peel, p) * (1.0 - m);        // lifted paper edge
	float shade = m * (1.0 - smoothstep(peel + 0.012, peel + 0.05, p)); // and the shadow it throws
	vec3 alb = a.rgb * tint * (1.0 + curl * 0.35);
	alb = mix(alb, a2.rgb * (1.0 - shade * 0.5), m);
	vec3 nrm = normalize(mix(perturb(N, wp, UV * base_scale, n.xy, 1.0), perturb(N, wp, UV * 0.45, nn2.xy, 1.0), m));
	nrm = normalize(nrm + vec3(0.0, curl * 0.7, 0.0));
	float rim = smoothstep(hole - 0.045, hole, h);                    // crumbled gypsum around holes
	alb = mix(alb, vec3(0.62, 0.59, 0.54) * (0.5 + n2.b), rim);
	// water: broad staining, darker tide lines, vertical runs
	float run = texture(noise_tex, vec2(UV.x * 1.7, UV.y * 0.06)).g;
	float w = COLOR.g * 0.95 + (n1.a - 0.5) * 0.9 + (run - 0.5) * 0.55 * COLOR.a + (n2.r - 0.5) * 0.2 - 0.18;
	float tide = smoothstep(0.0, 0.03, w) * (1.0 - smoothstep(0.03, 0.12, w));
	alb = mix(alb, alb * vec3(0.62, 0.50, 0.33), clamp(w * 1.5, 0.0, 0.8));
	alb *= 1.0 - tide * vec3(0.18, 0.26, 0.36);
	// black mould creeping from damp corners and the skirting
	float mould = smoothstep(0.35, 0.95, COLOR.g * 0.7 + (1.0 - COLOR.a) * 0.25 + (n2.g - 0.5) * 1.6 + (n1.b - 0.5) * 0.6);
	alb = mix(alb, vec3(0.045, 0.05, 0.035), mould * 0.6);
	float grime = clamp(COLOR.b * 0.75 + (n1.g - 0.5) * 0.8, 0.0, 0.75);
	alb *= mix(vec3(1.0), vec3(0.56, 0.48, 0.38), grime);
	if (!FRONT_FACING) { alb = vec3(0.36, 0.30, 0.23) * (0.6 + 0.5 * n2.r); nrm = N; }
	ALBEDO = alb; ROUGHNESS = mix(n.b, 0.95, max(m, grime)); SPECULAR = 0.35; AO = n.a; AO_LIGHT_AFFECT = 0.3;
	NORMAL = normalize((VIEW_MATRIX * vec4(nrm, 0.0)).xyz);
}
