shader_type spatial;
render_mode diffuse_lambert;

uniform sampler2D albedo_tex : source_color, filter_nearest_mipmap, repeat_enable;
uniform bool has_albedo_tex = false;
uniform vec4 albedo_color : source_color = vec4(1.0);
uniform bool use_triplanar = false;
uniform vec3 uv_scale = vec3(1.0);
uniform vec3 emission_color : source_color = vec3(0.0);
uniform sampler2D emission_tex : source_color, filter_nearest_mipmap, repeat_enable;
uniform bool has_emission_tex = false;
uniform float emission_energy = 0.0;
uniform float roughness_val : hint_range(0.0, 1.0) = 0.85;
uniform float color_posterize : hint_range(4.0, 32.0) = 18.0;
uniform vec3 shadow_tint : source_color = vec3(0.05, 0.10, 0.18);
uniform float shadow_strength : hint_range(0.0, 1.0) = 0.55;
uniform float moon_fill_strength : hint_range(0.0, 0.3) = 0.12;
uniform float halftone_strength : hint_range(0.0, 1.0) = 0.0;
uniform float hatch_strength : hint_range(0.0, 1.0) = 0.0;
uniform float rim_strength : hint_range(0.0, 0.8) = 0.16;
// Desgaste de veiculos: lama na parte baixa, sujeira no teto e ferrugem em manchas (0 = desligado)
uniform sampler2D grime_tex : filter_nearest_mipmap, repeat_enable;
uniform float grime_strength : hint_range(0.0, 1.0) = 0.0;
uniform float rust_strength : hint_range(0.0, 1.0) = 0.0;

global uniform vec3 cutaway_player_pos;
global uniform vec3 cutaway_cam_pos;
global uniform float cutaway_enabled;
global uniform float acid_decay;
global uniform float toon_enabled;

varying vec3 v_world_pos;
varying vec3 v_world_nrm;
varying vec3 v_local_pos;

float bayer4_cut(vec2 pos) {
	int x = int(mod(pos.x, 4.0));
	int y = int(mod(pos.y, 4.0));
	int idx = y * 4 + x;
	float m[16] = float[](
		0.0, 8.0, 2.0, 10.0,
		12.0, 4.0, 14.0, 6.0,
		3.0, 11.0, 1.0, 9.0,
		15.0, 7.0, 13.0, 5.0
	);
	return (m[idx] + 0.5) / 16.0;
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_local_pos = VERTEX;
}

vec3 sample_triplanar(vec3 wp, vec3 wn) {
	vec3 w = pow(abs(wn), vec3(4.0));
	w /= max(w.x + w.y + w.z, 0.0001);
	vec3 sx = texture(albedo_tex, wp.zy * uv_scale.zy).rgb;
	vec3 sy = texture(albedo_tex, wp.xz * uv_scale.xz).rgb;
	vec3 sz = texture(albedo_tex, wp.xy * uv_scale.xy).rgb;
	return sx * w.x + sy * w.y + sz * w.z;
}

void fragment() {
	// Recorte estilo Project Zomboid para paredes que tampam o personagem em qualquer um dos 4 angulos (sem furar sombras)
	if (cutaway_enabled > 0.5 && length(CAMERA_POSITION_WORLD - cutaway_cam_pos) < 1.2) {
		if (v_world_pos.y > cutaway_player_pos.y + 0.42) {
			vec3 p_center = cutaway_player_pos + vec3(0.0, 1.5, 0.0);
			vec3 cam_to_p = p_center - cutaway_cam_pos;
			float total_d = length(cam_to_p);
			vec3 ray_dir = cam_to_p / max(total_d, 0.001);
			vec3 cam_to_f = v_world_pos - cutaway_cam_pos;
			float proj = dot(cam_to_f, ray_dir);
			if (proj > 0.8 && proj < total_d - 0.72) {
				float perp_d = length(cam_to_f - ray_dir * proj);
				if (perp_d < 0.85) {
					float keep_f = smoothstep(0.35, 0.85, perp_d);
					if (keep_f <= 0.01 || bayer4_cut(FRAGCOORD.xy) > keep_f) {
						discard;
					}
				}
			}
		}
	}

	vec3 base = albedo_color.rgb;
	if (has_albedo_tex) {
		vec3 tex_col = use_triplanar ? sample_triplanar(v_world_pos, v_world_nrm) : texture(albedo_tex, UV * uv_scale.xy).rgb;
		base *= tex_col;
	}
	// Comprime brancos muito altos (~70%) para evitar carros ou paredes estourados sob postes
	float peak = max(base.r, max(base.g, base.b));
	if (peak > 0.70) {
		float compressed = 0.70 + (peak - 0.70) * 0.30;
		base *= compressed / peak;
	}
	// Corrosao progressiva da chuva acida controlada globalmente (0.0 cidade preservada ate 1.0 corroiida)
	float decay = clamp(acid_decay, 0.0, 1.0);
	float rough = roughness_val;
	if (decay > 0.001) {
		float streak = fract(sin(floor(v_world_pos.x * 3.0 + v_world_pos.z * 3.0) * 12.9898) * 43758.5453);
		float blotch = fract(sin(dot(floor(v_world_pos.xz * 2.0), vec2(127.1, 311.7))) * 43758.5453);
		float height_mask = clamp(1.0 - v_world_pos.y * 0.14, 0.25, 1.0);
		float acid_mask = clamp((streak * 0.55 + blotch * 0.45) * height_mask * decay * 1.15, 0.0, 0.75);
		vec3 rust_olive = mix(vec3(0.20, 0.14, 0.09), vec3(0.14, 0.20, 0.11), blotch);
		base = mix(base, base * 0.45 + rust_olive * 0.55, acid_mask);
		rough = mix(rough, 0.94, acid_mask);
	}
	if (grime_strength > 0.001) {
		vec3 gm = texture(grime_tex, v_local_pos.xz * 0.22 + v_local_pos.y * 0.07).rgb;
		float low = 1.0 - smoothstep(0.05, 0.55, v_local_pos.y);
		float up = clamp(v_world_nrm.y, 0.0, 1.0);
		float dirt = clamp(low * 0.85 + up * gm.b * 1.3 + gm.b * 0.25, 0.0, 1.0) * grime_strength;
		base = mix(base, base * vec3(0.55, 0.50, 0.42), dirt);
		float rust = smoothstep(0.48, 0.58, gm.b + low * 0.25 + (1.0 - up) * 0.05) * rust_strength;
		base = mix(base, vec3(0.34, 0.18, 0.09), rust * 0.65);
	}
	ALBEDO = base;
	ROUGHNESS = rough;
	METALLIC = 0.0;
	SPECULAR = mix(0.45, 0.08, clamp(rough, 0.0, 1.0));
	if (emission_energy > 0.001) {
		vec3 em = has_emission_tex ? texture(emission_tex, UV * uv_scale.xy).rgb : emission_color;
		EMISSION = em * emission_energy;
	}
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float atten = ATTENUATION;
	// Teste sem o visual toon: luz comum, sem bandas, sem sombra azulada, sem borda de luz
	if (toon_enabled < 0.5) {
		DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR / PI * clamp(ndl, 0.0, 1.0) * atten;
	} else {
		float lit = clamp(ndl, 0.0, 1.0) * atten;
		vec3 light_contrib = LIGHT_COLOR / PI;

		// Iluminacao suave estilo Valheim preservando a leitura pintada da textura
		float soft_lit = smoothstep(0.0, 0.85, lit) * 0.86 + lit * 0.14;
		vec3 shaded = ALBEDO * light_contrib * soft_lit;

		// Sombras frias em azul/teal mantendo profundidade sem virar preto chapado
		vec3 deep_shadow = ALBEDO * mix(vec3(0.06), shadow_tint, shadow_strength);
		// Preenchimento frio de luar: a sombra projetada (atten baixo) nao zera e fica legivel
		float moon_fill = (1.0 - clamp(atten, 0.0, 1.0)) * moon_fill_strength;
		DIFFUSE_LIGHT += shaded + deep_shadow * (1.0 - soft_lit) * 0.07 * clamp(atten, 0.0, 1.0) + ALBEDO * vec3(0.45, 0.62, 0.90) * moon_fill;

		// Brilho especular suave em superficies molhadas ou pintura de carros
		if (roughness_val < 0.72 && lit > 0.05) {
			vec3 half_v = normalize(LIGHT + VIEW);
			float ndh = max(dot(NORMAL, half_v), 0.0);
			float shininess = mix(48.0, 8.0, clamp(roughness_val, 0.0, 1.0));
			float spec = pow(ndh, shininess) * (1.0 - roughness_val) * 0.32 * atten;
			SPECULAR_LIGHT += LIGHT_COLOR * spec;
		}

		// Realce discreto na borda iluminada
		if (rim_strength > 0.001 && soft_lit > 0.22) {
			float fresnel = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
			float rim = smoothstep(0.60, 0.88, fresnel) * soft_lit;
			DIFFUSE_LIGHT += LIGHT_COLOR * (0.25 + 0.55 * ALBEDO) * rim * rim_strength * 0.22;
		}
	}
}
