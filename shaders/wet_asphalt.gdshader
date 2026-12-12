shader_type spatial;

uniform sampler2D albedo_tex : source_color, filter_nearest_mipmap, repeat_enable;
uniform sampler2D water_tex : source_color, filter_nearest_mipmap, repeat_enable;
uniform sampler2D macro_tex : filter_nearest_mipmap, repeat_enable;
uniform float tile_scale = 0.5;
uniform float macro_scale = 0.0625; // 1 ladrilho = 16 m a 64 px/m
uniform float puddle_level : hint_range(0.0, 1.0) = 0.66;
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
	v += 0.52 * vnoise(p);
	v += 0.31 * vnoise(p * 2.17 + vec2(4.2, 1.7));
	v += 0.17 * vnoise(p * 4.41 + vec2(1.1, 8.3));
	return v;
}

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv_world = wpos.xz * tile_scale;
	vec3 base = texture(albedo_tex, uv_world).rgb;

	// Pocas menores e com borda bem definida sobre asfalto escuro molhado
	vec2 qpos = floor(wpos.xz * 20.0) / 20.0;
	float n = fbm(qpos * 0.56 + vec2(1.7, 3.1));
	float puddle = smoothstep(puddle_level - 0.01, puddle_level + 0.055, n);

	// Agua acumulada fina junto aos meios-fios (sarjeta)
	float rz[5] = float[](-70.1, -34.1, 1.9, 37.9, 73.9);
	float rx[5] = float[](-72.5, -32.5, 23.5, 63.5, 103.5);
	float min_dz = 99.0;
	for (int i = 0; i < 5; i++) {
		min_dz = min(min_dz, abs(wpos.z - rz[i]));
	}
	float min_dx = 99.0;
	for (int i = 0; i < 5; i++) {
		min_dx = min(min_dx, abs(wpos.x - rx[i]));
	}
	float in_cross = step(min_dx, 3.6) * step(min_dz, 3.6);
	float gz = smoothstep(0.95, 0.15, abs(min_dz - 3.65)) * step(min_dz, 4.15);
	float gx = smoothstep(0.95, 0.15, abs(min_dx - 3.65)) * step(min_dx, 4.15);
	float gutter = max(gz, gx) * (1.0 - in_cross);
	float gutter_noise = vnoise(qpos * 1.4 + vec2(5.1, 2.3));
	float gutter_puddle = smoothstep(0.46, 0.54, gutter * (0.65 + 0.55 * gutter_noise));
	puddle = clamp(max(puddle, gutter_puddle), 0.0, 1.0);

	// Respingos de chuva frequentes nas pocas e gotas sutis no asfalto molhado
	vec2 rcell = floor(wpos.xz * 2.2);
	float cell_seed = hash21(rcell);
	vec2 jitter = vec2(hash21(rcell + vec2(17.3, 4.1)), hash21(rcell + vec2(9.2, 28.7))) - 0.5;
	vec2 ruv = fract(wpos.xz * 2.2) - 0.5 - jitter * 0.52;
	float drop_bucket = floor(TIME * 1.6 + cell_seed * 4.0);
	float active_drop = step(0.42, hash21(rcell + vec2(drop_bucket, drop_bucket * 0.37)));
	float rphase = fract(TIME * 1.6 + cell_seed * 6.28);
	float ring = smoothstep(0.045, 0.0, abs(length(ruv) - rphase * 0.30)) * (1.0 - rphase) * active_drop;
	float micro_splash = smoothstep(0.055, 0.0, length(ruv)) * (1.0 - rphase * 1.6) * active_drop;
	micro_splash = max(micro_splash, 0.0);

	// Macro: rachaduras (R), remendos de reparo (G) e manchas de sujeira (B) fora das pocas
	vec3 macro = texture(macro_tex, wpos.xz * macro_scale).rgb;
	float crack = macro.r;
	float repair = macro.g * (1.0 - crack);
	base = base * (1.0 + repair * 0.28 - macro.b * 0.30);

	// Asfalto escuro umido (sem manchas cinza lavadas)
	vec3 damp_asphalt = base * vec3(0.66, 0.74, 0.90);
	vec3 wet_asphalt = base * vec3(0.40, 0.48, 0.62);
	float damp_var = smoothstep(0.30, puddle_level, n);

	// Poca bem escura tipo espelho que reflete ceu frio e postes/lanterna reais via SPECULAR
	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec2 water_uv = wpos.xz * 0.28 + vec2(TIME * 0.012, TIME * 0.008);
	vec3 water_tex_col = texture(water_tex, water_uv).rgb;
	vec3 sky_ref = vec3(0.032, 0.062, 0.115);
	vec3 puddle_base = mix(vec3(0.012, 0.020, 0.038), water_tex_col * vec3(0.11, 0.16, 0.24), 0.18);
	vec3 water_col = mix(puddle_base, sky_ref, 0.14 + fresnel * 0.26);

	// Borda molhada mais escura ao redor da poca para recorte nitido (sem anel especular estourado)
	float rim_wet = smoothstep(puddle_level - 0.05, puddle_level, n) * (1.0 - puddle);
	vec3 col = mix(damp_asphalt, wet_asphalt, clamp(damp_var * 0.65 + rim_wet * 0.85, 0.0, 1.0));
	col = mix(col, water_col, puddle);
	col = mix(col, col * 0.12, crack * (1.0 - puddle * 0.7));
	col += vec3(0.24, 0.36, 0.48) * (ring * (0.22 * puddle + 0.04) + micro_splash * 0.10);

	ALBEDO = col;
	ROUGHNESS = mix(0.68, 0.06, puddle * puddle);
	METALLIC = 0.02;
	SPECULAR = mix(0.20, 0.55, puddle * puddle);
}
