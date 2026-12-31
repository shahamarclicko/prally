#ifdef CUT
uniform sampler2D leaves;
in vec2 v_spot;
#endif
out vec4 colour;
void main() {
#ifdef CUT
    vec2 dx = dFdx(v_spot) * vec2(2048.0, 1536.0), dy = dFdy(v_spot) * vec2(2048.0, 1536.0);
    if (texture(leaves, v_spot).a * (1.0 + 0.16 * log2(max(max(dot(dx, dx), dot(dy, dy)), 1.0))) < 0.42) discard;
#endif
    colour = vec4(1.0);
}
