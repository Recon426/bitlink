shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#define TRIPLANAR
#define CUSTOM_VERTEX
#include "res://shaders/surface_body.gdshaderinc"
// Submerged and splashed fountain stone: darkened, glossy, with animated caustics under the waterline.
uniform float water_level = 0.40;
varying float ly;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); ly = VERTEX.y;
}
float caustic(vec2 p, float t) {
	vec2 i = p; float c = 1.0; const float k = 0.005;
	for (int n = 0; n < 4; n++) {
		float tt = t * (1.0 - 3.5 / float(n + 1));
		i = p + vec2(cos(tt - i.x) + sin(tt + i.y), sin(tt - i.y) + cos(tt + i.x));
		c += 1.0 / length(vec2(p.x / (sin(i.x + tt) / k), p.y / (cos(i.y + tt) / k)));
	}
	c /= 4.0; c = 1.17 - pow(c, 1.4); return pow(abs(c), 8.0);
}
void fragment() {
	vec3 alb, nrm; float r, ao, met, keep;
	surface(UV, COLOR, FRONT_FACING, alb, nrm, r, ao, met, keep);
	float under = 1.0 - smoothstep(water_level - 0.01, water_level + 0.015, ly);
	float n = texture(noise_tex, wp.xz * 0.7 + wp.y).g;
	float scale = smoothstep(0.03, 0.0, abs(ly - water_level - 0.03 + (n - 0.5) * 0.04));  // lime scale at the waterline
	alb *= mix(vec3(0.62), vec3(0.50, 0.55, 0.44), under);
	alb = mix(alb, vec3(0.66, 0.63, 0.54), scale * 0.7);
	alb = mix(alb, vec3(0.10, 0.12, 0.045), under * smoothstep(0.42, 0.70, n) * 0.65);     // algae and silt
	alb *= 1.0 + under * clamp(caustic(mod(wp.xz * 5.2, 6.2831) - 250.0, TIME * 0.7 + 20.0), 0.0, 1.6) * 2.2 * clamp(nrm.y, 0.0, 1.0);
	ALBEDO = alb; ROUGHNESS = mix(clamp(r * 0.45, 0.12, 1.0), 0.6, under); AO = ao; AO_LIGHT_AFFECT = 0.3; SPECULAR = 0.5;
	NORMAL = normalize((VIEW_MATRIX * vec4(nrm, 0.0)).xyz);
}
