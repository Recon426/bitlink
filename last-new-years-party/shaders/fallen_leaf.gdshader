shader_type spatial;
render_mode cull_disabled, diffuse_burley;
// Scattered dead leaves; instance custom picks the colour.
uniform float dummy = 0.0;
varying vec4 cu;
void vertex() { cu = INSTANCE_CUSTOM; }
void fragment() {
	vec3 c = mix(vec3(0.095, 0.050, 0.022), vec3(0.215, 0.115, 0.042), cu.r); c = mix(c, vec3(0.140, 0.100, 0.062), step(0.7, cu.g)); c = mix(c, vec3(0.270, 0.185, 0.045), step(0.90, cu.b));
	float vein = smoothstep(0.035, 0.0, abs(UV.x - 0.5)) + 0.5 * smoothstep(0.06, 0.0, abs(fract(UV.y * 6.0 + abs(UV.x - 0.5) * 2.5) - 0.5));
	ALBEDO = c * (0.85 + 0.22 * vein); ROUGHNESS = 0.8; SPECULAR = 0.25; BACKLIGHT = c * 0.4;
}
