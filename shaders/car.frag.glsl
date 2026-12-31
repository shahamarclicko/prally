// Painted steel under clear lacquer. The livery's fourth channel says how shiny each spot is.
uniform sampler2D cars;
in vec3 v_place;
in vec3 v_normal;
in vec2 v_spot;
in vec4 v_mark;
in vec4 v_tint;
in vec3 v_more; // which livery, damage from 0 to 1, and glow from brake lamps
out vec4 colour;
void main() {
    float who = floor(v_more.x + 0.5);
    vec4 p = texture(cars, (v_spot + vec2(mod(who, 2.0), floor(who * 0.5))) * 0.5);
    vec3 n = normalize(v_normal);
    vec3 v = normalize(cam.xyz - v_place);
    float hurt = v_more.y;
    float soot = hurt * smoothstep(0.25, 0.75, fract(sin(dot(floor(v_spot * 48.0), vec2(12.98, 78.23))) * 43758.5) * 0.5 + 0.5 * hurt);
    vec3 c = mix(p.rgb, vec3(0.030, 0.026, 0.024), soot * 0.80) * v_tint.rgb;
    float gloss = v_mark.g * p.a * (1.0 - soot * 0.9);
    float s = lit(v_place, n);
    float face = max(dot(n, sunward.xyz), 0.0);
    vec3 o = c * (sunlight.rgb * (face * s) + around(n) * v_mark.a);
    float dark = 1.0 - smoothstep(0.02, 0.10, dot(c, vec3(0.333)));
    float f = mix(0.05, 0.13, dark * step(0.9, p.a)) + 0.75 * pow(clamp(1.0 - dot(v, n), 0.0, 1.0), 4.0);
    o += mirror(reflect(-v, n), 0.02 + 0.5 * (1.0 - p.a)) * (gloss * f * mix(0.45, 1.0, s) * mix(0.35, 1.0, v_mark.a));
    // Brake lamps: the red parts of the tail.
    float lamp = step(0.35, c.r) * step(c.g, 0.06) * step(0.72, v_spot.y) * step(v_spot.x, 0.41);
    o += vec3(3.2, 0.25, 0.12) * lamp * v_more.z;
    colour = vec4(finish(o, v_place), 1.0);
}
