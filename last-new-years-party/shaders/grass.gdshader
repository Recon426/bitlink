shader_type spatial;
render_mode cull_disabled, diffuse_burley;
// Modelled grass blades. UV.y runs up the blade. INSTANCE_CUSTOM: r dryness, g height trim.
#include "res://shaders/lib.gdshaderinc"
#include "res://shaders/wind.gdshaderinc"
uniform float bend = 0.35;
varying float dry;
varying float hue;
varying float big;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float h = max(w.y - o.y, 0.0);
	big = texture(noise_tex, o.xz * 0.045).a; dry = clamp(INSTANCE_CUSTOM.r + (COLOR.a - 0.5) * 0.5, 0.0, 1.0); hue = COLOR.a;
	w += wind_offset(w, h * bend, 0.004 * h * 4.0, COLOR.b);
	float an = COLOR.r * 6.28318; vec3 side = normalize(mat3(MODEL_MATRIX) * vec3(cos(an), 0.0, -sin(an)));
	w += side * (UV.x - 0.5) * clamp((distance(INV_VIEW_MATRIX[3].xyz, w) - 2.0) * 0.0016, 0.0, 0.035) * (1.0 - UV.y * 0.6);      // never thinner than about a pixel
	vec3 cam = INV_VIEW_MATRIX[3].xyz - w; cam.y = 0.0; float d = length(cam);
	w -= cam / max(d, 0.01) * smoothstep(0.85, 0.15, d) * h * 0.9; w.y -= smoothstep(0.8, 0.2, d) * h * 0.5;   // part around the walker
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}
void fragment() {
	vec3 g = mix(vec3(0.052, 0.082, 0.018), vec3(0.112, 0.145, 0.038), UV.y); g = mix(g, g * vec3(1.35, 1.12, 0.75), hue); g *= mix(vec3(0.78, 0.90, 0.80), vec3(1.15, 1.05, 0.85), big);
	vec3 d = mix(vec3(0.14, 0.10, 0.045), vec3(0.38, 0.30, 0.155), UV.y);
	vec3 c = mix(g, d, smoothstep(0.45, 0.85, dry + UV.y * 0.08));
	ALBEDO = c * mix(0.42, 1.0, smoothstep(0.0, 0.8, UV.y)); ROUGHNESS = 0.7; SPECULAR = 0.25; AO = mix(0.35, 1.0, UV.y); AO_LIGHT_AFFECT = 0.4;
	BACKLIGHT = c * vec3(0.8, 0.95, 0.4) * (0.25 + 0.5 * UV.y);
}
