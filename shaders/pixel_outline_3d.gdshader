shader_type spatial;
render_mode unshaded, depth_draw_never, depth_test_disabled, cull_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_nearest;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D normal_tex : hint_normal_roughness_texture, filter_nearest;

uniform float depth_threshold : hint_range(0.05, 2.0) = 0.36;
uniform float normal_threshold : hint_range(0.1, 1.5) = 0.62;
uniform float outline_strength : hint_range(0.0, 0.95) = 0.52;
uniform float crease_strength : hint_range(0.0, 0.85) = 0.16;
uniform float highlight_strength : hint_range(0.0, 0.45) = 0.08;
uniform vec3 ink_color : source_color = vec3(0.02, 0.035, 0.065);
uniform float max_outline_dist : hint_range(15.0, 120.0) = 44.0;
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

vec3 unpack_normal(vec2 uv) {
	return normalize(texture(normal_tex, uv).xyz * 2.0 - 1.0);
}

void fragment() {
	vec3 col = texture(screen_tex, SCREEN_UV).rgb;
	if (!enabled) {
		ALBEDO = col;
	} else {
		vec2 px = 1.0 / VIEWPORT_SIZE;
		float d0 = linear_depth(SCREEN_UV, INV_PROJECTION_MATRIX);
		if (d0 > max_outline_dist) {
			ALBEDO = col;
		} else {
			vec3 n0 = unpack_normal(SCREEN_UV);
			float scale_tol = max(0.22, d0 * 0.034);
			float dist_fade = 1.0 - smoothstep(max_outline_dist * 0.62, max_outline_dist, d0);

			vec2 offs[4] = vec2[](
				vec2(px.x, 0.0),
				vec2(-px.x, 0.0),
				vec2(0.0, px.y),
				vec2(0.0, -px.y)
			);

			float depth_edge = 0.0;
			float crease_edge = 0.0;
			float convex_hi = 0.0;

			for (int i = 0; i < 4; i++) {
				vec2 uv_n = clamp(SCREEN_UV + offs[i], vec2(0.0), vec2(1.0));
				float dn = linear_depth(uv_n, INV_PROJECTION_MATRIX);
				float diff = dn - d0;

				// Silhueta externa nitida de 1 pixel
				if (diff > depth_threshold * scale_tol) {
					depth_edge = 1.0;
				}

				// Vincos internos sutis e realce de quina superior
				if (abs(diff) < scale_tol * 1.35) {
					vec3 nn = unpack_normal(uv_n);
					float ndiff = length(n0 - nn);
					if (ndiff > normal_threshold) {
						float up_bias = n0.y - nn.y;
						if (up_bias > 0.28 && i >= 2) {
							convex_hi = 1.0;
						} else {
							crease_edge = 1.0;
						}
					}
				}
			}

			vec3 out_col = col;
			if (depth_edge > 0.5) {
				out_col = mix(col, ink_color, outline_strength * dist_fade);
			} else if (crease_edge > 0.5) {
				out_col = mix(col, ink_color, crease_strength * dist_fade);
			} else if (convex_hi > 0.5) {
				out_col = col + vec3(0.08, 0.12, 0.16) * highlight_strength * dist_fade;
			}
			ALBEDO = out_col;
		}
	}
}
