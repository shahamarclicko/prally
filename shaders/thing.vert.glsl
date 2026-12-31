layout(location = 0) in vec3 a_place;
layout(location = 1) in vec3 a_normal;
layout(location = 2) in vec2 a_spot;
layout(location = 3) in vec4 a_mark;
layout(location = 4) in vec4 i_x;
layout(location = 5) in vec4 i_y;
layout(location = 6) in vec4 i_z;
layout(location = 7) in vec4 i_tint;
layout(location = 8) in vec3 i_more;
out vec3 v_place;
out vec3 v_normal;
out vec2 v_spot;
out vec4 v_mark;
out vec4 v_tint;
out vec3 v_more;

#ifdef LIVES
vec2 turned(vec2 v, float a) { float s = sin(a), c = cos(a); return vec2(v.x * c - v.y * s, v.x * s + v.y * c); }

// A cow. Marks say what each corner turns about (y and z), which part of the body it is on and how fully it follows.
// The game says: how far it is through a step and how big the step is, how low the head is and where it looks, and the tail.
void walk(inout vec3 p, inout vec3 n) {
    float k = -i_more.x - 1.0, stride = floor(k) / 31.0, step_ = fract(k) * 6.2832;
    float code = floor(a_mark.b * 255.0 + 0.5), part = floor(code / 36.0), w = (code - part * 36.0) / 35.0;
    vec2 root = vec2(a_mark.r * 3.0 - 1.5, a_mark.g * 2.0);
    if (part < 0.5) return;
    if (part < 1.5) {
        float low = fract(i_more.y), look = floor(i_more.y) / 31.5 - 1.0, a = -1.7 * low * w, b = -0.7 * look * w * (1.0 - 0.4 * low);
        p.yz = root + turned(p.yz - root, a) + vec2(0.10, -0.10) * low * w;
        n.yz = turned(n.yz, a);
        p.xy = turned(p.xy - vec2(0.0, root.x), b) + vec2(0.0, root.x);
        n.xy = turned(n.xy, b);
    } else if (part < 2.5) {
        p.xz = turned(p.xz - vec2(0.0, root.y), i_more.z * w) + vec2(0.0, root.y);
        n.xz = turned(n.xz, i_more.z * w);
    } else {
        // Hind left, front left, hind right, front right, a quarter of a step apart.
        float turn = step_ + (part < 3.5 ? 1.5708 : part < 4.5 ? 4.7124 : part < 5.5 ? 0.0 : 3.1416), a = 0.38 * stride * sin(turn) * w;
        p.yz = root + turned(p.yz - root, a);
        p.z += 0.13 * stride * max(cos(turn), 0.0) * w * w;
        n.yz = turned(n.yz, a);
    }
}

// How far a tube man leans at a height, sideways and forwards. Waves run up him, and now and then he folds over.
vec2 lean(float u, float t) {
    float fold = smoothstep(0.30, 0.95, sin(t * 0.83 + 2.0 * sin(t * 0.37))) * smoothstep(0.30, 0.64, u);
    return vec2(0.62 * u * sin(t * 2.9 - u * 3.2) + 0.30 * u * sin(t * 5.3 - u * 6.0 + 1.3) + 1.75 * fold * clamp(3.0 * sin(t * 0.41 + 1.0), -1.0, 1.0),
                0.38 * u * sin(t * 2.3 + 2.0 - u * 2.7) + 0.45 * fold);
}

// A man of cloth, five and a half metres tall and full of wind: his spine is walked up in short straight pieces.
void dance(inout vec3 p, inout vec3 n) {
    float t = cam.w * 1.15 + (-i_more.x - 100.0) * 37.0, arm = a_mark.b * 2.0 - 1.0;
    bool body = abs(arm) < 0.01;
    float high = body ? p.z : 3.75, left = max(high - 0.3, 0.0), step_ = 0.76;
    vec3 at = vec3(0.0, 0.0, min(high, 0.3));
    for (int i = 0; i < 7; i++) {
        float len = min(left, step_);
        vec2 a = lean((float(i) * step_ + len * 0.5) / 5.4, t);
        at += vec3(sin(a.x), cos(a.x) * sin(a.y), cos(a.x) * cos(a.y)) * len;
        left -= len;
    }
    vec2 a = lean(max(high - 0.3, 0.0) / 5.4, t);
    vec3 up = vec3(sin(a.x), cos(a.x) * sin(a.y), cos(a.x) * cos(a.y));
    vec3 right = normalize(vec3(cos(a.x), 0.0, -sin(a.x))), ahead = cross(up, right);
    vec3 q = vec3(p.xy, 0.0), m = n;
    if (!body) {
        // Arms flap from the shoulder, each in its own time.
        float side = sign(arm), b = side * abs(arm) * (0.75 * sin(t * 6.1 + side * 1.4) - 0.45 * sin(t * 1.9 + side)) + side * 0.12;
        q = vec3(turned(vec2(p.x, p.z - 3.75), b), p.y).xzy;
        m = vec3(turned(vec2(n.x, n.z), b), n.y).xzy;
    }
    p = at + right * q.x + ahead * q.y + up * q.z;
    n = right * m.x + ahead * m.y + up * m.z;
}
#endif

void main() {
    vec3 place = a_place, normal = a_normal;
    v_mark = a_mark;
    v_more = i_more;
#ifdef LIVES
    if (i_more.x < -50.0) { dance(place, normal); v_more = vec3(0.0); }
    else if (i_more.x < 0.0) { walk(place, normal); v_more = vec3(0.0); v_mark = vec4(0.0, 0.05, 0.0, a_mark.a); }
#endif
    vec4 p = vec4(place, 1.0);
    vec3 at = vec3(dot(i_x, p), dot(i_y, p), dot(i_z, p));
#ifdef SWAYS
    // Leaves and cloth move a little with the wind, each in its own time.
    float t = cam.w * 1.7 + i_x.w * 0.37 + i_y.w * 0.23 + a_place.x * 0.6 + a_place.y * 0.5;
    if (i_more.x >= 0.0) at += a_mark.b * vec3(0.10 * sin(t) + 0.05 * sin(t * 2.7), 0.08 * cos(t * 0.83) + 0.04 * sin(t * 3.1), 0.05 * sin(t * 1.3));
#endif
    v_place = at;
    v_normal = normalize(vec3(dot(i_x.xyz, normal), dot(i_y.xyz, normal), dot(i_z.xyz, normal)));
    v_spot = a_spot;
    v_tint = i_tint;
#ifdef SHADOW
    gl_Position = sun * vec4(at, 1.0);
#else
    gl_Position = eye * vec4(at, 1.0);
#endif
}
