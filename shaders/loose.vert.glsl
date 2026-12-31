layout(location = 0) in vec3 a_place;
layout(location = 1) in vec2 a_spot;
layout(location = 2) in vec4 a_ink;
out vec3 v_place;
out vec2 v_spot;
out vec4 v_ink;
void main() {
    v_place = a_place;
    v_spot = a_spot;
    v_ink = a_ink;
#ifdef GLASS
    gl_Position = vec4(a_place.x * 2.0 / glass.x - 1.0, 1.0 - a_place.y * 2.0 / glass.y, 0.0, 1.0);
#else
    gl_Position = eye * vec4(a_place, 1.0);
#endif
}
