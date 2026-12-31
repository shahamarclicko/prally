layout(location = 0) in vec3 a_place;
layout(location = 1) in vec3 a_normal;
layout(location = 2) in vec2 a_spot;
layout(location = 3) in vec4 a_mark;
out vec3 v_place;
out vec3 v_normal;
out vec2 v_spot;
out vec4 v_mark;
void main() {
    v_place = a_place;
    v_normal = a_normal;
    v_spot = a_spot;
    v_mark = a_mark;
    gl_Position = eye * vec4(a_place, 1.0);
}
