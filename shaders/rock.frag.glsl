uniform sampler2D rock;
uniform sampler2D grass;
in vec3 v_place;
in vec3 v_normal;
in vec2 v_spot;
in vec4 v_mark;
in vec4 v_tint;
in vec3 v_more;
out vec4 colour;
void main() {
    vec4 k = texture(rock, v_spot * 8.0);
    float big = texture(rock, v_spot * 1.7 + 0.3).g;
    vec4 g = texture(grass, v_place.xy / 12.0);
    vec3 n = normalize(v_normal);
    vec3 c = k.rgb * v_tint.rgb * (0.55 + 0.90 * big);
    c = mix(c, g.rgb * 0.92, smoothstep(0.35, 0.65, v_mark.b * 1.25 + (g.a - k.a) * 0.45));
    float s = lit(v_place, n);
    float face = max(dot(n, sunward.xyz), 0.0);
    vec3 o = c * (sunlight.rgb * (face * s) + around(n) * v_mark.a);
    colour = vec4(finish(o, v_place), 1.0);
}
