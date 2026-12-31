// Smoke, dust, fire and marks on the ground. Texture numbers above 2 mean light that adds to what is behind it.
uniform sampler2D sprites;
in vec3 v_place;
in vec2 v_spot;
in vec4 v_ink;
out vec4 colour;
void main() {
    float adds = step(1.5, v_spot.x);
    vec4 t = texture(sprites, v_spot - vec2(2.0 * adds, 0.0));
    float a = t.a * v_ink.a;
    colour = vec4(t.rgb * v_ink.rgb * a, a * (1.0 - adds));
}
