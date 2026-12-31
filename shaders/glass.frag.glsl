// Everything on the glass. z picks the look: 0 plain colour, 1 a picture, 2 a letter, 3 a letter's thick outline,
// and from 100 up a rounded line whose half length, in line widths, is what is above 100.
uniform sampler2D badge;
in vec3 v_place;
in vec2 v_spot;
in vec4 v_ink;
out vec4 colour;
void main() {
    float z = v_place.z;
    vec4 t = texture(badge, v_spot);
    vec4 c = v_ink;
    float beyond = max(abs(v_spot.x) - (z - 100.0), 0.0);
    float d = length(vec2(beyond, v_spot.y));
    float soft = fwidth(d);
    float near = fwidth(t.a) * 0.75 + 0.0001;
    if (z > 99.0) c.a *= 1.0 - smoothstep(1.0 - 1.5 * soft, 1.0, d);
    else if (z > 2.5) c.a *= smoothstep(0.17 - near, 0.17 + near, t.a);
    else if (z > 1.5) c.a *= smoothstep(0.5 - near, 0.5 + near, t.a);
    else if (z > 0.5) c *= t;
    colour = vec4(c.rgb * c.a, c.a);
}
