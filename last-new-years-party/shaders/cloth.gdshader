shader_type spatial;
render_mode cull_disabled, diffuse_burley;
// Rotted fabric: moth holes, frayed hems (COLOR.r high near an open edge), sun bleach, earth stains.
#include "res://shaders/lib.gdshaderinc"
uniform sampler2D base_a : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D base_n : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 tint : source_color = vec3(1.0);
uniform float decay = 1.0;
uniform float sparkle = 0.0;
varying vec3 lp;
varying vec3 wp;
varying vec3 wn;
void vertex() { lp = VERTEX; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
void fragment() {
	vec4 n = texture(noise_tex, UV * 0.55 + COLOR.a * 7.0), f = texture(noise_tex, UV * 2.3 + COLOR.a * 3.0);
	float thread = texture(base_a, UV * 4.0).a;
	float d = COLOR.r * 0.85 + (n.r - 0.5) * 1.5 + (f.g - 0.5) * 0.55 + (thread - 0.5) * 0.16;
	if (d * decay > 0.62) discard;
	float fray = smoothstep(0.42, 0.62, d * decay);
	vec4 a = texture(base_a, UV * 7.0), nn = texture(base_n, UV * 7.0);
	vec3 N = normalize(wn) * (FRONT_FACING ? 1.0 : -1.0);
	vec3 alb = a.rgb * 1.5 * tint;
	float bleach = smoothstep(0.1, 0.9, N.y) * (0.35 + 0.4 * n.g);
	alb = mix(alb, vec3(dot(alb, vec3(0.33))) * vec3(1.25, 1.18, 1.0) + 0.03, bleach * 0.7);
	alb = mix(alb, vec3(0.13, 0.095, 0.06), clamp((n.g - 0.38) * 1.6 + fray * 0.4, 0.0, 0.8));
	vec3 nrm = perturb(N, wp, UV * 7.0, nn.xy, 1.0);
	ROUGHNESS = 0.96; SPECULAR = 0.2;
	if (sparkle > 0.0) {   // surviving sequins
		vec2 c = floor(UV * 210.0); float h = fract(sin(dot(c, vec2(12.99, 78.23))) * 43758.5);
		float s = step(0.42, h) * step(length(fract(UV * 210.0) - 0.5), 0.45) * (1.0 - fray) * step(n.g, 0.60) * sparkle;
		nrm = normalize(nrm + (vec3(h, fract(h * 17.0), fract(h * 53.0)) - 0.5) * 0.7 * s); METALLIC = s * 0.8; ROUGHNESS = mix(0.95, 0.35, s); alb = mix(alb, tint * 1.4, s * 0.7);
	}
	ALBEDO = alb; AO = nn.a; BACKLIGHT = alb * 0.25;
	NORMAL = normalize((VIEW_MATRIX * vec4(nrm, 0.0)).xyz);
}
