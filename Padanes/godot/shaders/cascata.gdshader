// Acqua che cade (veli dalle coppe, zampillo, getti): strisce che scorrono verso il basso lungo la UV v.
shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never;

uniform vec3 tint : source_color = vec3(0.8, 0.93, 1.0);
uniform float speed = 1.6;
uniform float density = 1.0;

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}

void fragment() {
	vec2 uv = vec2(UV.x * 60.0 * density, UV.y * 2.0 - TIME * speed);
	float s = noise(uv) * 0.55 + noise(uv * vec2(2.7, 3.0) + 7.0) * 0.3 + noise(uv * vec2(6.0, 5.0) + 3.0) * 0.15;
	float streak = smoothstep(0.45, 0.85, s);
	float fade = smoothstep(0.0, 0.08, UV.y) * (1.0 - smoothstep(0.85, 1.0, UV.y) * 0.5);
	float fr = pow(1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0), 2.0);
	ALBEDO = tint;
	ROUGHNESS = 0.05;
	SPECULAR = 0.7;
	EMISSION = tint * (0.12 + 0.35 * streak);
	ALPHA = clamp((0.06 + 0.5 * streak + 0.2 * fr) * fade, 0.0, 0.75);
}
