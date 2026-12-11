shader_type canvas_item;

uniform float color_steps : hint_range(8.0, 64.0) = 32.0;
uniform float dither_strength : hint_range(0.0, 1.0) = 0.14;
uniform float vignette_strength : hint_range(0.0, 1.0) = 0.18;
uniform bool pixel_fx_enabled = true;

float bayer4(vec2 pos) {
	int x = int(mod(pos.x, 4.0));
	int y = int(mod(pos.y, 4.0));
	int idx = y * 4 + x;
	float m[16] = float[](
		0.0, 8.0, 2.0, 10.0,
		12.0, 4.0, 14.0, 6.0,
		3.0, 11.0, 1.0, 9.0,
		15.0, 7.0, 13.0, 5.0
	);
	return (m[idx] / 16.0) - 0.5;
}

void fragment() {
	vec4 col = texture(TEXTURE, UV);
	if (!pixel_fx_enabled) {
		COLOR = col;
	} else {
		vec2 px = TEXTURE_PIXEL_SIZE;
		vec2 grid_pos = floor(UV / px);

		float d = bayer4(grid_pos) * (dither_strength / color_steps);
		vec3 rgb = clamp(col.rgb + vec3(d), 0.0, 1.0);
		rgb = floor(rgb * color_steps + 0.5) / color_steps;

		vec2 centered = UV * 2.0 - 1.0;
		float vig = 1.0 - dot(centered, centered) * 0.28 * vignette_strength;
		rgb *= clamp(vig, 0.72, 1.0);

		COLOR = vec4(rgb, col.a);
	}
}
