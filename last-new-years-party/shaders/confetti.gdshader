shader_type spatial;
render_mode cull_disabled;
varying vec3 c;
void vertex() { float h = INSTANCE_CUSTOM.r * 5.0; c = h < 1.0 ? vec3(0.42, 0.06, 0.05) : h < 2.0 ? vec3(0.55, 0.38, 0.09) : h < 3.0 ? vec3(0.07, 0.13, 0.30) : h < 4.0 ? vec3(0.09, 0.24, 0.11) : vec3(0.50, 0.46, 0.36); c = mix(c, vec3(0.22, 0.18, 0.13), 0.25 + 0.4 * INSTANCE_CUSTOM.g); }
void fragment() { ALBEDO = c; ROUGHNESS = 0.8; SPECULAR = 0.3; }
