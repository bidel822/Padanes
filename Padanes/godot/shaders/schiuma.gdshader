// Schiuma dove l'acqua cade: bianco che ribolle.
shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

varying vec3 lp;
void vertex() { lp = VERTEX; }

void fragment() {
	float a = atan(lp.z, lp.x);
	float n = noise(vec2(a * 9.0, TIME * 3.0)) * 0.6 + noise(vec2(a * 23.0 + 3.0, TIME * 5.0)) * 0.4;
	ALBEDO = vec3(0.92, 0.97, 1.0);
	ROUGHNESS = 0.4;
	EMISSION = vec3(0.12, 0.14, 0.15);
	ALPHA = smoothstep(0.25, 0.75, n) * 0.85;
}
