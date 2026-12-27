shader_type spatial;
render_mode depth_draw_always, specular_schlick_ggx, cull_back;
// Basin water: flow-mapped ripples, rings from every falling stream, refraction with depth tint, planar reflection, foam.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D flow_map : repeat_disable, filter_linear;      // RG velocity, B foam, A depth
uniform sampler2D reflection_tex : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform float planar = 0.0;                                       // 1 while the mirrored camera is running
uniform vec2 impacts[10];
uniform vec3 deep : source_color = vec3(0.045, 0.085, 0.062);
uniform float flow_speed = 0.55;
varying vec3 lp;
varying vec3 wp;
void vertex() { lp = VERTEX; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
vec2 slope(vec2 p) {
	const float e = 0.012;
	float c = texture(noise_tex, p).g;
	return vec2(texture(noise_tex, p + vec2(e, 0.0)).g - c, texture(noise_tex, p + vec2(0.0, e)).g - c) / e;
}
void fragment() {
	vec4 fm = texture(flow_map, UV);
	vec2 flow = vec2(fm.r * 2.0 - 1.0, 1.0 - fm.g * 2.0);
	// two half-period phases, cross-faded, so the texture is dragged along the current without stretching
	float t = TIME * flow_speed, p0 = fract(t), p1 = fract(t + 0.5), w = abs(1.0 - 2.0 * p0);
	vec2 q0 = lp.xz * 0.55 - flow * p0 * 0.30, q1 = lp.xz * 0.55 - flow * p1 * 0.30 + 0.37;
	vec2 g = mix(slope(q0), slope(q1), w) * (0.018 + 0.032 * length(flow));
	float ringfoam = 0.0;
	for (int i = 0; i < 10; i++) {                                // expanding capillary rings
		vec2 d = lp.xz - impacts[i]; float r = length(d) + 1e-4;
		float a = exp(-r * 3.4) * smoothstep(0.02, 0.10, r);
		float ph = r * 74.0 - TIME * 11.0 + float(i) * 2.1;
		g += d / r * cos(ph) * a * 0.20; ringfoam += exp(-r * r * 90.0);
	}
	vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
	vec3 nv = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	float ndv = clamp(dot(nv, VIEW), 0.0, 1.0);
	float fres = 0.02 + 0.98 * pow(1.0 - ndv, 5.0);
	vec2 off = nv.xy * 0.045;
	float dz = texture(depth_tex, SCREEN_UV + off).r;
	vec4 vp = INV_PROJECTION_MATRIX * vec4((SCREEN_UV + off) * 2.0 - 1.0, dz, 1.0);
	float thick = max(0.0, -vp.z / vp.w + VERTEX.z);
	if (thick <= 0.0) { off = vec2(0.0); vec4 v2 = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0); thick = max(0.0, -v2.z / v2.w + VERTEX.z); }
	vec3 below = textureLod(screen_tex, SCREEN_UV + off, 0.6).rgb;
	vec3 absorb = exp(-thick * vec3(1.55, 0.72, 1.05));
	vec3 body = below * absorb + deep * (1.0 - absorb) * 0.55;
	vec2 ruv = vec2(1.0 - SCREEN_UV.x, SCREEN_UV.y) + vec2(-nv.x, nv.y) * 0.06;
	vec3 refl = texture(reflection_tex, ruv).rgb;
	vec3 f0n = mix(texture(noise_tex, q0 * 2.6).rgb, texture(noise_tex, q1 * 2.6).rgb, w);
	float foam = smoothstep(0.52, 0.80, fm.b * 0.85 + ringfoam * 0.5 + (f0n.g - 0.5) * 1.3 + (f0n.b - 0.5) * 0.5);
	ALBEDO = vec3(0.80, 0.84, 0.80) * foam;
	EMISSION = (mix(body, refl, fres * planar)) * (1.0 - foam * 0.85);
	ROUGHNESS = mix(0.045, 0.9, foam); SPECULAR = 0.5 * mix(1.0, 0.35, planar); METALLIC = 0.0;
	NORMAL = nv;
	ALPHA = smoothstep(0.0, 0.03, thick + 0.012);
}
