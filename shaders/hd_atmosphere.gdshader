shader_type canvas_item;
render_mode blend_add;

uniform float rain_intensity : hint_range(0.0, 1.0) = 1.0;
uniform float glow_intensity : hint_range(0.0, 2.0) = 1.0;
uniform vec2 screen_size = vec2(1280.0, 720.0);

// Ate 12 luzes visiveis projetadas para a tela: xy = UV (0..1), z = raio em UV, w = intensidade
uniform int light_count = 0;
uniform vec4 light_pos_rad[12];
uniform vec4 light_cols[12];

// Cone volumetrico da lanterna projetado na tela
uniform float flash_active = 0.0;
uniform vec2 flash_origin = vec2(0.5, 0.5);
uniform vec2 flash_dir = vec2(1.0, 0.0);
uniform float flash_len = 0.28;
uniform float flash_half_angle = 0.36;

float hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}

// Camada de gotas finas em leve diagonal na resolucao nativa da janela
float rain_layer(vec2 uv, float cols, float rows, float speed, float slant, float density, float thickness) {
	vec2 p = uv;
	p.x += p.y * slant;
	p.y -= TIME * speed;

	vec2 grid = vec2(p.x * cols, p.y * rows);
	vec2 id = floor(grid);
	vec2 f = fract(grid);

	float rnd = hash12(id + vec2(cols * 0.13, rows * 0.27));
	if (rnd < density) {
		return 0.0;
	}

	float x_off = mix(0.18, 0.82, hash12(id + vec2(17.1, 3.7)));
	float streak_len = mix(0.32, 0.72, hash12(id + vec2(9.4, 21.3)));
	float y_start = mix(0.05, 0.95 - streak_len, hash12(id + vec2(41.2, 11.8)));

	float dx = abs(f.x - x_off);
	float line_x = 1.0 - smoothstep(0.0, thickness, dx);

	float t = (f.y - y_start) / max(streak_len, 0.001);
	float in_seg = step(0.0, t) * step(t, 1.0);
	// Cauda suave em cima e ponta um pouco mais nitida embaixo
	float fade_y = smoothstep(0.0, 0.25, t) * smoothstep(1.0, 0.72, t);
	return line_x * in_seg * fade_y;
}

void fragment() {
	vec2 uv = UV;
	float aspect = screen_size.x / max(screen_size.y, 1.0);
	vec3 add_col = vec3(0.0);
	float light_boost = 0.0;

	// 1. Halos volumetricos suaves dos postes e lojas em resolucao nativa
	if (glow_intensity > 0.001) {
		for (int i = 0; i < 12; i++) {
			if (i >= light_count) {
				break;
			}
			vec4 lp = light_pos_rad[i];
			vec4 lc = light_cols[i];
			if (lp.w <= 0.001 || lp.z <= 0.001) {
				continue;
			}
			vec2 d = (uv - lp.xy) * vec2(aspect, 1.0);
			float dist = length(d);
			float r = lp.z;

			// Nucleo suave + nevoa atmosferica ampla ao redor da luminaria
			float core = exp(-pow(dist / max(r * 0.32, 0.003), 2.0));
			float halo = exp(-pow(dist / max(r * 0.90, 0.005), 1.65));
			float w = (core * 0.22 + halo * 0.15) * lp.w * glow_intensity;
			add_col += lc.rgb * w;
			light_boost += halo * lp.w;
		}
	}

	// 2. Cone volumetrico suave da lanterna na resolucao nativa
	if (flash_active > 0.01 && glow_intensity > 0.001) {
		vec2 rel = (uv - flash_origin) * vec2(aspect, 1.0);
		vec2 dir = normalize(flash_dir * vec2(aspect, 1.0) + vec2(0.0001, 0.0));
		float along = dot(rel, dir);
		if (along > 0.0 && along < flash_len) {
			float perp = abs(rel.x * (-dir.y) + rel.y * dir.x);
			float half_w = 0.012 + along * tan(flash_half_angle);
			float edge = 1.0 - smoothstep(half_w * 0.35, half_w, perp);
			float dist_fade = (1.0 - smoothstep(flash_len * 0.18, flash_len, along)) * smoothstep(0.0, 0.025, along);
			float beam = edge * dist_fade * flash_active * 0.14 * glow_intensity;
			add_col += vec3(1.0, 0.93, 0.78) * beam;
			light_boost += edge * dist_fade * flash_active * 0.9;
		}
	}

	// 3. Chuva fina, transparente e em leve diagonal em 3 camadas de profundidade (HD nativo)
	if (rain_intensity > 0.001) {
		float r_far = rain_layer(uv, 155.0, 14.0, 1.55, 0.16, 0.62, 0.055);
		float r_mid = rain_layer(uv, 105.0, 9.5, 2.15, 0.18, 0.70, 0.048);
		float r_near = rain_layer(uv, 68.0, 6.2, 2.95, 0.20, 0.80, 0.042);

		float rain_alpha = (r_far * 0.11 + r_mid * 0.16 + r_near * 0.21) * rain_intensity;
		// Gotas brilham um pouco mais quando passam na frente de postes ou da lanterna
		vec3 rain_col = mix(vec3(0.46, 0.62, 0.80), vec3(0.95, 0.84, 0.66), clamp(light_boost * 0.55, 0.0, 0.75));
		add_col += rain_col * rain_alpha * (1.0 + clamp(light_boost * 0.65, 0.0, 0.95));
	}

	COLOR = vec4(add_col, 1.0);
}
