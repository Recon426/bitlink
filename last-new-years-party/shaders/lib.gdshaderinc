// Shared helpers. Texture layout: *_a = albedo + height, *_n = normal.xy + roughness + AO.
global uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
global uniform vec4 wind;           // xz direction, y gust strength, w speed

vec3 perturb(vec3 N, vec3 P, vec2 uv, vec2 nxy, float strength) {
	// Cotangent frame from derivatives: no stored tangents needed, works on every generated mesh.
	vec3 dp1 = dFdx(P), dp2 = dFdy(P);
	vec2 d1 = dFdx(uv), d2 = dFdy(uv);
	vec3 a = cross(dp2, N), b = cross(N, dp1);
	vec3 T = a * d1.x + b * d2.x, B = a * d1.y + b * d2.y;
	float s = inversesqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
	float h = sign(dot(cross(dp1, dp2), N)); // handedness of the screen-space frame
	vec2 n = (nxy * 2.0 - 1.0) * strength;
	return normalize(N + (T * n.x - B * n.y) * s * h);
}
vec3 tri_weights(vec3 n) { vec3 w = pow(abs(n), vec3(5.0)); return w / (w.x + w.y + w.z); }
