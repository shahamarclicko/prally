uniform highp sampler2DShadow shade;

// 1 in sunlight, 0 in shadow, with soft edges.
float lit(vec3 at, vec3 n) {
    vec3 p = (sun * vec4(at + n * 0.09, 1.0)).xyz * 0.5 + 0.5;
#ifdef METAL
    p.y = 1.0 - p.y;
#endif
    vec2 edge = min(p.xy, 1.0 - p.xy);
    float inside = smoothstep(0.0, 0.06, min(edge.x, edge.y));
    if (inside <= 0.0 || p.z > 1.0) return 1.0;
    const float t = 1.35 / 2048.0;
    float s = texture(shade, vec3(p.xy + t * vec2(-0.94, -0.40), p.z)) + texture(shade, vec3(p.xy + t * vec2(0.40, -0.94), p.z))
            + texture(shade, vec3(p.xy + t * vec2(0.94, 0.40), p.z)) + texture(shade, vec3(p.xy + t * vec2(-0.40, 0.94), p.z))
            + texture(shade, vec3(p.xy, p.z));
    return mix(1.0, s * 0.2, inside * sunward.w);
}

vec3 around(vec3 n) { return mix(bounce.rgb, skylight.rgb, n.z * 0.5 + 0.5); }

// What a shiny surface sees: a bright sky with soft clouds, a dark band of trees, then earth.
vec3 mirror(vec3 r, float rough) {
    float up = r.z;
    vec3 high = mix(vec3(0.80, 0.90, 1.05), vec3(0.24, 0.42, 0.78), smoothstep(0.10, 0.95, up));
    float cloud = smoothstep(0.35, 0.75, sin(r.x * 3.1 + r.y * 1.7 + 0.6) * 0.5 + 0.5) * smoothstep(0.15, 0.5, up);
    high = mix(high, vec3(1.15, 1.12, 1.08), cloud * 0.55);
    vec3 low = mix(vec3(0.10, 0.12, 0.05), vec3(0.34, 0.25, 0.16), 1.0 - smoothstep(-0.6, -0.05, up));
    float edge = 0.03 + rough * 0.5;
    vec3 c = mix(low, high, smoothstep(0.10 - edge, 0.10 + edge, up));
    float s = max(dot(r, sunward.xyz), 0.0);
    return c + sunlight.rgb * (pow(s, mix(900.0, 24.0, rough)) * mix(9.0, 0.5, rough));
}

// How much of something to leave when it stands between the camera and the player's car: nothing may ever hide the car.
float clear_view(vec3 at) {
    vec3 up = normalize(cam.xyz - hero.xyz);
    vec3 d = at - hero.xyz;
    float along = dot(d, up);
    float off = length(d - up * along);
    return max(smoothstep(2.2, 3.9, off), 1.0 - smoothstep(1.6, 2.6, along)) * 0.88 + 0.12;
}

// Smoothed edges also make things see-through, by covering part of each dot. Without them, whole dots are left out instead.
void thin_out(float a) {
#ifdef COARSE
    if (a <= fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))))) discard;
#endif
}

// The last step for everything in the world: calm and darken what is far from the player, add haze, then fit it to the screen.
// Valleys far below the road lie in blue air, which shows how high the road is.
vec3 finish(vec3 c, vec3 at) {
    c = mix(c, haze.rgb * 0.62, 0.42 * smoothstep(1.5, 11.0, hero.z - at.z));
    float off = smoothstep(hero.w * 0.55, hero.w * 1.9, length(at.xy - hero.xy));
    float grey = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(c, vec3(grey), 0.18 * off) * (1.0 - 0.30 * off);
    c = mix(c, haze.rgb, haze.a * smoothstep(42.0, 120.0, length(at - cam.xyz)));
    c = c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14);
    return pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2));
}
