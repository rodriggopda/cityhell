shader_type spatial;
render_mode diffuse_lambert, specular_disabled, cull_disabled;

uniform sampler2D albedo_tex : source_color, filter_nearest_mipmap, repeat_enable;
uniform bool has_albedo_tex = false;
uniform vec4 albedo_color : source_color = vec4(1.0);
uniform bool use_triplanar = false;
uniform vec3 uv_scale = vec3(1.0);
uniform vec3 emission_color : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform float roughness_val : hint_range(0.0, 1.0) = 0.90;
uniform float color_posterize : hint_range(4.0, 32.0) = 18.0;
uniform vec3 shadow_tint : source_color = vec3(0.04, 0.09, 0.16);
uniform float shadow_strength : hint_range(0.0, 1.0) = 0.62;
uniform float halftone_strength : hint_range(0.0, 1.0) = 0.0;
uniform float hatch_strength : hint_range(0.0, 1.0) = 0.0;
uniform float rim_strength : hint_range(0.0, 0.8) = 0.14;
uniform float alpha_scissor : hint_range(0.0, 1.0) = 0.45;
uniform float foliage_light : hint_range(0.0, 1.0) = 0.30; // luz propria das folhas: copa verde legivel a noite

global uniform vec3 cutaway_player_pos;
global uniform vec3 cutaway_cam_pos;
global uniform float cutaway_enabled;
global uniform float toon_enabled;

varying vec3 v_world_pos;
varying vec3 v_local_pos;
varying vec3 v_world_nrm;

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
	v_local_pos = VERTEX;
	v_world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	// Recorte estilo Project Zomboid tambem nas copas que tampam o personagem na isometrica
	if (cutaway_enabled > 0.5 && length(CAMERA_POSITION_WORLD - cutaway_cam_pos) < 1.2) {
		if (v_world_pos.y > cutaway_player_pos.y + 0.55) {
			vec3 p_center = cutaway_player_pos + vec3(0.0, 1.5, 0.0);
			vec3 cam_to_p = p_center - cutaway_cam_pos;
			float total_d = length(cam_to_p);
			vec3 ray_dir = cam_to_p / max(total_d, 0.001);
			vec3 cam_to_f = v_world_pos - cutaway_cam_pos;
			float proj = dot(cam_to_f, ray_dir);
			if (proj > 0.8 && proj < total_d - 0.65) {
				float perp_d = length(cam_to_f - ray_dir * proj);
				if (perp_d < 1.0) {
					float keep_f = smoothstep(0.45, 1.0, perp_d);
					if (keep_f <= 0.01 || bayer4_cut(FRAGCOORD.xy) > keep_f) {
						discard;
					}
				}
			}
		}
	}
	vec3 base = albedo_color.rgb;
	float alpha = albedo_color.a;
	if (has_albedo_tex) {
		vec4 tex_rgba = texture(albedo_tex, UV * uv_scale.xy);
		base *= tex_rgba.rgb;
		alpha *= tex_rgba.a;
	}

	// Copa em tufos com 3 faixas verticais: base escura na sombra, topo mais claro pegando ceu noturno
	float height_f = clamp((v_local_pos.y - 1.6) / 3.4, 0.0, 1.0);
	float up_f = clamp(v_world_nrm.y * 0.5 + 0.5, 0.0, 1.0);
	float canopy_t = clamp(height_f * 0.62 + up_f * 0.38, 0.0, 1.0);
	float canopy_band = mix(0.42, 0.72, smoothstep(0.22, 0.46, canopy_t));
	canopy_band = mix(canopy_band, 1.02, smoothstep(0.58, 0.84, canopy_t));

	// Traz a folhagem para a paleta umida noturna (sem verde neon autoluminoso)
	vec3 canopy_tint = mix(vec3(0.52, 0.68, 0.76), vec3(0.84, 0.94, 0.90), smoothstep(0.35, 0.85, canopy_t));
	ALBEDO = base * canopy_tint * canopy_band * 0.78;

	// Folhas (pixel mais verde que vermelho): paleta pintada, sombra verde escura, meio verde vivo e topo amarelo esverdeado
	float lum = dot(base, vec3(0.30, 0.55, 0.15));
	float leafy = smoothstep(0.0, 0.035, base.g - max(base.r, base.b));
	vec3 leaf = mix(vec3(0.08, 0.19, 0.11), vec3(0.20, 0.40, 0.14), smoothstep(0.03, 0.17, lum));
	leaf = mix(leaf, vec3(0.50, 0.66, 0.22), smoothstep(0.15, 0.32, lum) * (0.35 + 0.65 * canopy_t));
	leaf *= mix(0.70, 1.15, canopy_t);
	ALBEDO = mix(ALBEDO, leaf, leafy);
	EMISSION = leaf * foliage_light * leafy * (0.45 + 0.55 * canopy_t);
	ALPHA = alpha;
	ALPHA_SCISSOR_THRESHOLD = alpha_scissor;
	ROUGHNESS = roughness_val;
	METALLIC = 0.0;
	SPECULAR = 0.0;
	if (emission_energy > 0.001) {
		EMISSION += emission_color * emission_energy;
	}
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float atten = ATTENUATION;
	// Teste sem o visual toon: luz comum, sem bandas, sem sombra azulada
	if (toon_enabled < 0.5) {
		DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR / PI * clamp(ndl, 0.0, 1.0) * atten;
	} else {
		// Luz transpassa levemente as folhas, mas mantém 3 faixas suaves distintas
		float wrap_ndl = clamp((ndl + 0.22) / 1.22, 0.0, 1.0);
		float lit = wrap_ndl * atten;
		vec3 light_contrib = LIGHT_COLOR / PI;

		float b1 = smoothstep(0.06, 0.24, lit) * 0.32;
		float b2 = smoothstep(0.38, 0.68, lit) * 0.68;
		float band = b1 + b2;

		vec3 shaded = ALBEDO * light_contrib * band;
		vec3 shadow_col = ALBEDO * mix(vec3(0.04), shadow_tint, shadow_strength);
		DIFFUSE_LIGHT += shaded + shadow_col * (1.0 - band) * 0.06 * clamp(atten, 0.0, 1.0);
	}
}
