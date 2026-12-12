shader_type spatial;
render_mode diffuse_lambert;

uniform sampler2D albedo_tex : source_color, filter_nearest_mipmap, repeat_enable;
uniform sampler2D macro_tex : filter_nearest_mipmap, repeat_enable;
uniform bool has_albedo_tex = true;
uniform vec4 albedo_color : source_color = vec4(0.56, 0.60, 0.66, 1.0);
uniform bool use_triplanar = true;
uniform vec3 uv_scale = vec3(0.5);
uniform float macro_scale = 0.03125;
uniform float roughness_val : hint_range(0.0, 1.0) = 0.88;
uniform float color_posterize : hint_range(4.0, 32.0) = 12.0;
uniform vec3 shadow_tint : source_color = vec3(0.05, 0.10, 0.18);
uniform float shadow_strength : hint_range(0.0, 1.0) = 0.55;
uniform float moon_fill_strength : hint_range(0.0, 0.3) = 0.12;
uniform float rim_strength : hint_range(0.0, 0.8) = 0.16;

global uniform float acid_decay;
global uniform float toon_enabled;

varying vec3 v_world_pos;
varying vec3 v_world_nrm;

vec3 sample_triplanar(vec3 wp, vec3 wn) {
	vec3 w = pow(abs(wn), vec3(4.0));
	w /= max(w.x + w.y + w.z, 0.0001);
	vec3 sx = texture(albedo_tex, wp.zy * uv_scale.zy).rgb;
	vec3 sy = texture(albedo_tex, wp.xz * uv_scale.xz).rgb;
	vec3 sz = texture(albedo_tex, wp.xy * uv_scale.xy).rgb;
	return sx * w.x + sy * w.y + sz * w.z;
}

float curb_distance_z(float z) {
	float edges[10] = float[](-74.1, -66.1, -38.1, -30.1, -2.1, 5.9, 33.9, 41.9, 69.9, 77.9);
	float result = 999.0;
	for (int i = 0; i < 10; i++) {
		result = min(result, abs(z - edges[i]));
	}
	return result;
}

float curb_distance_x(float x) {
	float edges[10] = float[](-76.5, -68.5, -36.5, -28.5, -0.5, 7.5, 59.5, 67.5, 99.5, 107.5);
	float result = 999.0;
	for (int i = 0; i < 10; i++) {
		result = min(result, abs(x - edges[i]));
	}
	return result;
}

void vertex() {
	v_world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 base = albedo_color.rgb;
	if (has_albedo_tex) {
		vec3 tex_col = use_triplanar ? sample_triplanar(v_world_pos, v_world_nrm) : texture(albedo_tex, UV * uv_scale.xy).rgb;
		base *= tex_col;
	}

	vec3 wear = texture(macro_tex, v_world_pos.xz * macro_scale).rgb;
	float curb_dist = min(curb_distance_z(v_world_pos.z), curb_distance_x(v_world_pos.x));
	float curb_wet = 1.0 - smoothstep(0.18, 2.2, curb_dist);
	float damp = clamp(max(wear.g * 0.72, curb_wet * 0.78), 0.0, 0.88);
	float stain = smoothstep(0.42, 0.66, wear.r);
	float grime = clamp(wear.r * 0.55 + stain * 0.42, 0.0, 0.92);
	float oil = clamp(wear.b * 0.30 + smoothstep(0.55, 0.78, wear.b) * 0.38, 0.0, 0.62);
	base = mix(base, base * vec3(0.62, 0.58, 0.50), grime);
	base = mix(base, base * vec3(0.53, 0.64, 0.76), damp * 0.36);
	base = mix(base, base * vec3(0.40, 0.39, 0.35), oil);

	float decay = clamp(acid_decay, 0.0, 1.0);
	if (decay > 0.001) {
		base = mix(base, base * vec3(0.62, 0.58, 0.48), grime * decay * 0.28);
	}
	float peak = max(base.r, max(base.g, base.b));
	if (peak > 0.70) {
		base *= (0.70 + (peak - 0.70) * 0.30) / peak;
	}
	ALBEDO = base;
	ROUGHNESS = mix(roughness_val, 0.56, damp * 0.62);
	METALLIC = 0.0;
	SPECULAR = mix(0.08, 0.17, damp);
}

void light() {
	float ndl = dot(NORMAL, LIGHT);
	float atten = ATTENUATION;
	if (toon_enabled < 0.5) {
		DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR / PI * clamp(ndl, 0.0, 1.0) * atten;
	} else {
		float lit = clamp(ndl, 0.0, 1.0) * atten;
		float soft_lit = smoothstep(0.0, 0.85, lit) * 0.86 + lit * 0.14;
		vec3 deep_shadow = ALBEDO * mix(vec3(0.06), shadow_tint, shadow_strength);
		float moon_fill = (1.0 - clamp(atten, 0.0, 1.0)) * moon_fill_strength;
		DIFFUSE_LIGHT += ALBEDO * LIGHT_COLOR / PI * soft_lit;
		DIFFUSE_LIGHT += deep_shadow * (1.0 - soft_lit) * 0.07 * clamp(atten, 0.0, 1.0);
		DIFFUSE_LIGHT += ALBEDO * vec3(0.45, 0.62, 0.90) * moon_fill;
	}
}
