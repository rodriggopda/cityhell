shader_type canvas_item;

uniform float color_steps : hint_range(6.0, 64.0) = 32.0;
uniform float dither_strength : hint_range(0.0, 1.0) = 0.0;
uniform float chroma_offset : hint_range(0.0, 2.5) = 0.0;
uniform float vignette_strength : hint_range(0.0, 1.0) = 0.26;
uniform float saturation_boost : hint_range(0.8, 1.4) = 1.08;
uniform vec3 shadow_indigo : source_color = vec3(0.04, 0.09, 0.16);
uniform bool pixel_fx_enabled = true;

// Pos cartoon: faixas de luz chapadas, cor saturada e contorno de tinta pelas bordas da imagem
global uniform float cartoon_post;
uniform float cartoon_bands : hint_range(3.0, 12.0) = 10.0;
uniform float cartoon_edge : hint_range(0.05, 0.9) = 0.5;
uniform float cartoon_saturation : hint_range(1.0, 1.8) = 1.05;
uniform float cartoon_lift : hint_range(0.0, 0.6) = 0.0;
uniform vec3 cartoon_shadow : source_color = vec3(0.05, 0.10, 0.18);
uniform vec3 cartoon_ink : source_color = vec3(0.02, 0.03, 0.06);

void fragment() {
	vec4 col = texture(TEXTURE, UV);
	if (cartoon_post > 0.5) {
		vec2 px = TEXTURE_PIXEL_SIZE;
		vec3 rgb = col.rgb;
		float tl = sqrt(dot(texture(TEXTURE, UV + vec2(-px.x, -px.y)).rgb, vec3(0.299, 0.587, 0.114)));
		float tc = sqrt(dot(texture(TEXTURE, UV + vec2(0.0, -px.y)).rgb, vec3(0.299, 0.587, 0.114)));
		float tr = sqrt(dot(texture(TEXTURE, UV + vec2(px.x, -px.y)).rgb, vec3(0.299, 0.587, 0.114)));
		float ml = sqrt(dot(texture(TEXTURE, UV + vec2(-px.x, 0.0)).rgb, vec3(0.299, 0.587, 0.114)));
		float mr = sqrt(dot(texture(TEXTURE, UV + vec2(px.x, 0.0)).rgb, vec3(0.299, 0.587, 0.114)));
		float bl = sqrt(dot(texture(TEXTURE, UV + vec2(-px.x, px.y)).rgb, vec3(0.299, 0.587, 0.114)));
		float bc = sqrt(dot(texture(TEXTURE, UV + vec2(0.0, px.y)).rgb, vec3(0.299, 0.587, 0.114)));
		float br = sqrt(dot(texture(TEXTURE, UV + vec2(px.x, px.y)).rgb, vec3(0.299, 0.587, 0.114)));
		float gx = -tl - 2.0 * ml - bl + tr + 2.0 * mr + br;
		float gy = -tl - 2.0 * tc - tr + bl + 2.0 * bc + br;
		float edge = smoothstep(cartoon_edge, cartoon_edge * 2.0, length(vec2(gx, gy)));
		rgb = pow(max(rgb, vec3(0.0)), vec3(1.0 - cartoon_lift * 0.45)) + cartoon_shadow * cartoon_lift * (1.0 - clamp(dot(rgb, vec3(0.299, 0.587, 0.114)) * 3.0, 0.0, 1.0));
		float lum = dot(rgb, vec3(0.299, 0.587, 0.114));
		float x = sqrt(lum) * cartoon_bands;
		float q = (floor(x) + smoothstep(0.40, 0.60, fract(x))) / cartoon_bands;
		rgb *= clamp(q * q / max(lum, 0.03), 0.8, 1.35);
		float l2 = dot(rgb, vec3(0.299, 0.587, 0.114));
		rgb = mix(vec3(l2), rgb, cartoon_saturation);
		COLOR = vec4(clamp(mix(rgb, cartoon_ink, edge * 0.45), 0.0, 1.0), col.a);
	} else if (!pixel_fx_enabled) {
		COLOR = col;
	} else {
		vec3 rgb = col.rgb;

		// Contraste filmico preservando pretos profundos (sem levantar sombras para cinza)
		float lum = dot(rgb, vec3(0.299, 0.587, 0.114));
		float shadow_mask = 1.0 - smoothstep(0.02, 0.42, lum);
		float high_mask = smoothstep(0.45, 0.92, lum);

		// Split-toning: sombras em azul/teal frio, luzes em ambar quente
		vec3 cool_grade = vec3(0.84, 0.98, 1.15);
		vec3 warm_grade = vec3(1.08, 0.99, 0.88);
		rgb *= mix(vec3(1.0), cool_grade, shadow_mask * 0.45);
		rgb *= mix(vec3(1.0), warm_grade, high_mask * 0.42);

		// Leve contraste preservando leitura das silhuetas e ombro nos brancos
		rgb = pow(max(rgb, vec3(0.0)), vec3(1.02));
		rgb = rgb / (vec3(1.0) + max(rgb - vec3(0.82), vec3(0.0)) * 0.35);

		// Saturacao limpa controlada
		float l2 = dot(rgb, vec3(0.299, 0.587, 0.114));
		rgb = mix(vec3(l2), rgb, saturation_boost);

		vec2 centered = UV * 2.0 - 1.0;
		float edge = clamp(dot(centered, centered), 0.0, 1.0);
		float vig = 1.0 - edge * 0.34 * vignette_strength;
		rgb *= clamp(vig, 0.62, 1.0);

		COLOR = vec4(clamp(rgb, 0.0, 1.0), col.a);
	}
}
