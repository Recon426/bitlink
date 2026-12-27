shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
#define TRIPLANAR
#include "res://shaders/surface_body.gdshaderinc"

void fragment() {
	vec3 alb, nrm; float r, ao, met, keep;
	surface(UV, COLOR, FRONT_FACING, alb, nrm, r, ao, met, keep);
	ALBEDO = alb; ROUGHNESS = clamp(r, 0.04, 1.0); METALLIC = met; AO = ao; AO_LIGHT_AFFECT = 0.35; SPECULAR = specular;
	NORMAL = normalize((VIEW_MATRIX * vec4(nrm, 0.0)).xyz);
}
