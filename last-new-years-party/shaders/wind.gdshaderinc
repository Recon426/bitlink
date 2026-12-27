// Two-layer wind: slow trunk sway plus fast leaf flutter, both driven by the shared gust value.
vec3 wind_offset(vec3 world, float height, float flutter, float phase) {
	float g = wind.y; vec2 d = normalize(wind.xz + vec2(1e-4));
	float t = TIME;
	float sway = sin(t * 0.9 + dot(world.xz, d) * 0.22) * 0.6 + sin(t * 1.7 + world.x * 0.31 + world.z * 0.27) * 0.4;
	float wave = texture(noise_tex, world.xz * 0.018 - d * t * 0.035).r - 0.35;
	vec3 o = vec3(d.x, 0.0, d.y) * (sway * 0.35 + wave * 1.6) * g * height;
	o += vec3(sin(t * 7.3 + phase * 31.0 + world.y * 5.0), sin(t * 9.1 + phase * 17.0) * 0.6, cos(t * 6.7 + phase * 23.0 + world.x * 5.0)) * flutter * (0.35 + g);
	return o;
}
