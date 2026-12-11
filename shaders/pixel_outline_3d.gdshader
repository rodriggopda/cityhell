shader_type spatial;
render_mode unshaded, depth_draw_never, depth_test_disabled, cull_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;

uniform float depth_threshold : hint_range(0.05, 2.0) = 0.42;
uniform float outline_darken : hint_range(0.0, 0.85) = 0.38;
uniform bool enabled = true;

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

float linear_depth(vec2 uv, mat4 inv_proj) {
	float d = texture(depth_tex, uv).r;
	vec3 ndc = vec3(uv * 2.0 - 1.0, d);
	vec4 view = inv_proj * vec4(ndc, 1.0);
	view.xyz /= view.w;
	return -view.z;
}

void fragment() {
	vec3 col = texture(screen_tex, SCREEN_UV).rgb;
	if (!enabled) {
		ALBEDO = col;
	} else {
		vec2 px = 1.0 / VIEWPORT_SIZE;
		float d0 = linear_depth(SCREEN_UV, INV_PROJECTION_MATRIX);
		float scale_tol = max(0.28, d0 * 0.04);

		vec2 offs[4] = vec2[](
			vec2(px.x, 0.0),
			vec2(-px.x, 0.0),
			vec2(0.0, px.y),
			vec2(0.0, -px.y)
		);

		float depth_edge = 0.0;
		for (int i = 0; i < 4; i++) {
			vec2 uv_n = clamp(SCREEN_UV + offs[i], vec2(0.0), vec2(1.0));
			float dn = linear_depth(uv_n, INV_PROJECTION_MATRIX);
			if (dn - d0 > depth_threshold * scale_tol) {
				depth_edge = 1.0;
			}
		}

		ALBEDO = depth_edge > 0.5 ? col * (1.0 - outline_darken) : col;
	}
}
