// Specchio d'acqua delle fontane: increspature che partono da dove cade l'acqua, riflesso di Fresnel.
shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_always;

uniform vec3 deep : source_color = vec3(0.06, 0.2, 0.22);
uniform vec3 shallow : source_color = vec3(0.3, 0.58, 0.6);
uniform float ring_r = 1.3;      // raggio dove cade il velo d'acqua (m, nel riferimento del modello)
uniform float alpha = 0.82;

varying vec3 lp;

void vertex() {
	lp = VERTEX;
}

float h(vec2 p) {
	float d = length(p);
	float r = abs(d - ring_r);
	float w = sin(r * 26.0 - TIME * 5.0) * exp(-r * 2.2) * 0.6;
	w += sin(p.x * 7.0 + TIME * 1.3) * 0.12 + sin(p.y * 8.5 - TIME * 1.1) * 0.12;
	w += sin((p.x + p.y) * 13.0 + TIME * 2.3) * 0.05;
	return w;
}

void fragment() {
	vec2 p = lp.xz;
	float e = 0.02;
	float gx = (h(p + vec2(e, 0.0)) - h(p - vec2(e, 0.0))) / (2.0 * e);
	float gz = (h(p + vec2(0.0, e)) - h(p - vec2(0.0, e))) / (2.0 * e);
	vec3 n = normalize(vec3(-gx * 0.05, 1.0, -gz * 0.05));
	NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(n, 0.0)).xyz);
	float fr = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = mix(deep, shallow, 0.35 + 0.65 * fr);
	ROUGHNESS = 0.04;
	SPECULAR = 0.8;
	float sparkle = smoothstep(0.55, 0.9, h(p) * 0.8);
	EMISSION = shallow * (0.05 + 0.25 * sparkle);
	ALPHA = clamp(alpha + fr * 0.15, 0.0, 1.0);
}
