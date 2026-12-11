shader_type spatial;

uniform sampler2D albedo_tex : source_color, filter_nearest, repeat_enable;
uniform float tile_scale = 0.45;
uniform float puddle_level : hint_range(0.0, 1.0) = 0.54;
uniform float rain_speed = 3.2;

varying vec3 wpos;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

float fbm(vec2 p) {
	float v = 0.0;
	v += 0.55 * vnoise(p);
	v += 0.30 * vnoise(p * 2.13 + vec2(4.2, 1.7));
	v += 0.15 * vnoise(p * 4.31 + vec2(1.1, 8.3));
	return v;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv_world = wpos.xz * tile_scale;
	vec3 base = texture(albedo_tex, uv_world).rgb;

	// Variacao de umidade e desgaste no asfalto (em grade pixelada)
	vec2 qpos = floor(wpos.xz * 12.0) / 12.0;
	float n = fbm(qpos * 0.28 + vec2(1.7, 3.1));
	float puddle = smoothstep(puddle_level, puddle_level + 0.12, n);

	// Pingos esparsos e irregulares nas pocas (sem cara de grade)
	vec2 rcell = floor(wpos.xz * 1.4);
	float cell_seed = hash21(rcell);
	vec2 jitter = vec2(hash21(rcell + vec2(17.3, 4.1)), hash21(rcell + vec2(9.2, 28.7))) - 0.5;
	vec2 ruv = fract(wpos.xz * 1.4) - 0.5 - jitter * 0.55;
	float active_drop = step(0.62, hash21(rcell + floor(TIME * 0.7)));
	float rphase = fract(TIME * 0.85 + cell_seed * 6.28);
	float ring = smoothstep(0.025, 0.0, abs(length(ruv) - rphase * 0.28)) * (1.0 - rphase) * puddle * active_drop;

	// Faixa mais escura de agua acumulada perto do meio-fio (z ~= -2.0 e z ~= 5.7)
	float gutter = smoothstep(1.3, 0.0, abs(wpos.z + 2.0)) + smoothstep(1.3, 0.0, abs(wpos.z - 5.7));
	puddle = clamp(puddle + gutter * 0.45, 0.0, 1.0);

	vec3 dry_col = base * vec3(0.86, 0.90, 0.98);
	vec3 wet_col = base * vec3(0.42, 0.52, 0.64) + vec3(ring * 0.08);

	ALBEDO = mix(dry_col, wet_col, puddle);
	ROUGHNESS = mix(0.68, 0.06, puddle);
	METALLIC = mix(0.04, 0.28, puddle);
	SPECULAR = mix(0.35, 0.85, puddle);
}
