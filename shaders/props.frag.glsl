uniform sampler2D props;
in vec3 v_place;
in vec3 v_normal;
in vec2 v_spot;
in vec4 v_mark;
in vec4 v_tint;
in vec3 v_more;
out vec4 colour;
void main() {
    float clear = clear_view(v_place);
    thin_out(clear);
    vec3 c = texture(props, v_spot).rgb;
    c *= mix(vec3(1.0), v_tint.rgb, v_mark.r);
    vec3 n = normalize(v_normal);
    float s = lit(v_place, n);
    float face = max(dot(n, sunward.xyz), 0.0);
    vec3 v = normalize(cam.xyz - v_place);
    vec3 o = c * (sunlight.rgb * (face * s) + around(n) * v_mark.a);
    float f = 0.04 + 0.6 * pow(clamp(1.0 - dot(v, n), 0.0, 1.0), 4.0);
    o += mirror(reflect(-v, n), 0.45) * (v_mark.g * f * mix(0.4, 1.0, s) * v_mark.a);
    o += c * v_more.y;
    colour = vec4(finish(o, v_place), clear);
}
