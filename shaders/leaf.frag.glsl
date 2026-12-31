uniform sampler2D leaves;
in vec3 v_place;
in vec3 v_normal;
in vec2 v_spot;
in vec4 v_mark;
in vec4 v_tint;
in vec3 v_more;
out vec4 colour;
void main() {
    vec4 t = texture(leaves, v_spot);
    // Far away, thin blades average out to almost nothing. Thicken them again, so plants keep their shape.
    vec2 dx = dFdx(v_spot) * vec2(2048.0, 1536.0), dy = dFdy(v_spot) * vec2(2048.0, 1536.0);
    t.a *= 1.0 + 0.16 * log2(max(max(dot(dx, dx), dot(dy, dy)), 1.0));
    float inside = clamp((t.a - 0.42) / max(fwidth(t.a), 0.0001) + 0.5, 0.0, 1.0), clear = clear_view(v_place), a = inside * clear;
    if (a < 0.08) discard;
    thin_out(step(0.5, inside) * clear);
    // No two leaves are quite the same green.
    vec3 c = t.rgb * v_tint.rgb * mix(vec3(0.80, 0.86, 0.82), vec3(1.20, 1.12, 0.92), v_mark.g);
    vec3 n = normalize(v_normal);
    float s = lit(v_place, vec3(0.0, 0.0, 1.0));
    float face = clamp(dot(n, sunward.xyz) * 0.72 + 0.28, 0.0, 1.0);
    vec3 v = normalize(cam.xyz - v_place);
    float through = pow(clamp(dot(-v, sunward.xyz) * 0.5 + 0.5, 0.0, 1.0), 2.0);
    vec3 o = c * (sunlight.rgb * (face * mix(0.18, 1.0, s) * v_mark.a) + around(n) * v_mark.a * 1.05);
    o += c * vec3(0.75, 0.95, 0.25) * sunlight.rgb * (0.22 * through * s * v_mark.a);
    colour = vec4(finish(o, v_place), a);
}
