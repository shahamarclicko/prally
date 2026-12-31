// Grass, dry meadow, clay and loose gravel, each photographed from above. Which one shows depends on the distance to the
// road, and where two meet the higher one wins, so grass hangs over the edge of the road instead of fading into it.
// Marks on the road: from 0.5 for dark red earth to 1 for pale sand, how muddy, how stony, sky.
// Marks beside it: 0, 0, how near to the water of a pond or field, sky.
uniform sampler2D grass;
uniform sampler2D meadow;
uniform sampler2D dirt;
uniform sampler2D rough;
uniform sampler2D map;
uniform sampler2D waves;
in vec3 v_place;
in vec3 v_normal;
in vec2 v_spot;
in vec4 v_mark;
out vec4 colour;

// A soft hump: 1 in the middle, fading to both sides.
float hump(float x) { return exp(-x * x); }

float over(float amount, float high, float low, float soft) { return smoothstep(-soft, soft, amount * 2.0 - 1.0 + (high - low) * 0.9); }

void main() {
    vec2 w = v_place.xy;
    vec4 m = texture(map, (w - vec2(-80.0, -152.0)) / vec2(520.0, 416.0));
    float d = m.r * 24.0;
    vec4 g = texture(grass, w / 12.0);
    vec4 e = texture(meadow, w / 12.0 + 0.37);
    vec4 r = texture(rough, w / 8.0 + 0.21);
    vec4 c = texture(dirt, w / 9.0);
    // The same pictures again, much larger, only to vary the brightness: this hides the repeats.
    float on = step(0.25, v_mark.r), pale = v_mark.r * 2.0 - 1.0;
    float broad = texture(meadow, w / 71.0).g - 0.48;
    float mid = texture(rough, w / 33.0).r - 0.46;
    float loose = texture(dirt, w / 27.0 + 0.4).r - 0.68;

    float dry = clamp(m.a + broad * 0.5, 0.0, 1.0);
    vec4 green = mix(g, e, over(dry, e.a, g.a, 0.55));
    green.rgb *= 1.0 + broad * 0.55 + mid * 0.45;

    float verge = 1.0 - smoothstep(7.2, 9.4, d + mid * 5.0 + loose * 3.0);
    float k = over(verge, r.a + 0.15, green.a, 0.34);
    green.rgb *= vec3(0.86, 0.90, 0.92);
    vec3 col = mix(green.rgb, r.rgb * (1.0 + broad * 0.5), k);
    float high = mix(green.a, r.a, k);

    // Sand along the water, and bare rocky earth where a slope is too steep for grass.
    float shore = max(1.0 - smoothstep(-1.05, -0.25, v_place.z + (r.a - 0.15) * 1.6 + mid * 1.2), (1.0 - on) * v_mark.b);
    float steep = 1.0 - smoothstep(0.60, 0.78, v_normal.z - (r.a - 0.15) * 0.5 + mid * 0.15);
    k = max(over(shore, r.a + 0.25, high, 0.30), over(steep, r.a + 0.3, high, 0.30) * 0.85);
    vec3 sand = mix(c.rgb * vec3(1.02, 1.42, 1.95), r.rgb * vec3(1.9, 2.3, 3.1), 0.35);
    col = mix(col, mix(r.rgb * vec3(1.25, 1.45, 1.9), sand, shore) * (1.0 + broad * 0.6), k);
    high = mix(high, r.a, k);

    float road = 1.0 - smoothstep(5.7, 7.3, d + mid * 2.6 + loose * 2.2);
    float q = over(road, c.a + 0.42, high, 0.30);
    float stony = on * v_mark.b;
    // Every stretch has its own earth: red, brown or sandy, and grey gravel where it is stony.
    vec3 earth = c.rgb * (pale < 0.5 ? mix(vec3(0.90, 0.69, 0.70), vec3(0.90, 0.82, 0.76), pale * 2.0) : mix(vec3(0.90, 0.82, 0.76), vec3(1.12, 1.42, 1.80), pale * 2.0 - 1.0));
    vec3 gravel = vec3(0.37, 0.335, 0.285) * (0.45 + 0.95 * (r.r * 1.3 + c.r * 0.85));
    vec3 clay = mix(earth, gravel, stony * smoothstep(0.10, 0.75, 0.55 + mid * 1.8 + (r.a - 0.15) * 2.2)) * (1.0 + mid * 0.75 + loose * 1.1);
    // Long streaks along the road from thousands of tyres, and darker damp ruts.
    float side = (v_spot.x - 0.5) * 24.0;
    float along = v_spot.y * 1371.0;
    vec3 streak = texture(dirt, vec2(side * 0.21, along * 0.011)).rgb;
    clay = mix(clay, clay * (0.36 + 0.95 * streak.g / 0.52), 0.62 * on * (1.0 - smoothstep(5.0, 7.4, d)));
    float rut = hump((d - 1.55) / 0.55) + 0.55 * hump((d - 3.5) / 0.7);
    clay *= 1.0 - rut * (0.27 + 0.10 * loose) * (1.0 - 0.4 * stony);
    clay *= 1.0 - 0.13 * smoothstep(4.2, 6.6, d);

    // Mud: a ragged patch, churned into furrows, dark and wet, with water standing in the low places.
    float blob = texture(waves, vec2(side * 0.095, along * 0.034) + 0.3).a;
    float mud = on * smoothstep(0.42, 0.52, v_mark.g + (blob - 0.5) * 0.55 + (c.a - 0.23) * 0.8 + (r.a - 0.154) * 0.5);
    float churn = 0.0;
    vec2 tilt = vec2(0.0);
    if (mud > 0.01) {
        vec2 f = vec2(side * 0.36 + 0.11 * sin(along * 0.21) + 0.06 * sin(along * 0.53), along * 0.052);
        float furrow = texture(dirt, f).a;
        // How the churned surface slopes, to catch the light.
        tilt = vec2(texture(dirt, f + vec2(0.015, 0.0)).a - furrow, 0.4 * (texture(dirt, f + vec2(0.0, 0.015)).a - furrow));
        churn = clamp((furrow - 0.23) * 6.0 + (c.a - 0.23) * 3.0, -1.0, 1.0);
        clay = mix(clay, c.rgb * vec3(0.185, 0.205, 0.24) * (1.0 + 0.60 * churn), mud);
    }
    col = mix(col, clay, q);

    // Rain left puddles in the ruts and hollows, and more of them in the mud.
    float hollow = m.b * 0.52 + rut * 0.27 - c.a * 0.42 + mid * 0.60 - 0.10 * smoothstep(3.0, 6.0, d) - 0.30 * stony;
    hollow = mix(hollow, 0.53 + (blob - 0.60) * 1.5 - churn * 0.05, mud);
    float wet = max(smoothstep(0.26, 0.50, hollow), mud * 0.7) * q;
    float pool = smoothstep(0.50, 0.56, hollow) * q;
    // The river keeps its edges wet, and the sun draws nets of light on its bed.
    float under = -1.5 - v_place.z;
    float soaked = smoothstep(-0.42, -0.04, under + (r.a - 0.15) * 0.5);
    col *= 1.0 - 0.42 * wet * (1.0 - mud) - 0.18 * pool;
    col *= mix(1.0, 0.50, max(soaked, (1.0 - on) * smoothstep(0.55, 0.95, v_mark.b)));
    wet = max(wet, soaked * (1.0 - smoothstep(0.0, 0.05, under)) * 0.5);
    pool *= 1.0 - soaked;

    // Furrows run along the road, so their slope is turned to lie across it.
    vec3 n = normalize(v_normal);
    vec2 right = normalize(vec2(dFdx(v_spot.x), dFdy(v_spot.x)) + 0.00001);
    n = normalize(n + mud * q * (1.0 - pool) * vec3(tilt.x * right.x - tilt.y * right.y, tilt.x * right.y + tilt.y * right.x, 0.0) * -2.6);
    float sunny = lit(v_place, n);
    float flat_ = max(sunward.z, 0.2);
    float face = max(dot(n, sunward.xyz), 0.0) / flat_;
    vec3 light = sunlight.rgb * (flat_ * mix(face, 1.0, pool) * sunny) + around(n) * m.g * v_mark.a;
    if (under > 0.0) {
        float net = min(texture(waves, w / 3.1 + cam.w * vec2(0.050, 0.031)).b, texture(waves, w / 2.7 - cam.w * vec2(0.037, 0.055) + 0.4).b);
        light += sunlight.rgb * (net * sunny * 1.5 * exp(-under * 1.3) * smoothstep(0.0, 0.10, under));
    }
    vec3 out_ = col * light;
    // Water swallows red light first, so the bed turns green and then blue the deeper it lies.
    if (under > 0.0) out_ *= exp(-under * vec3(1.35, 0.34, 0.40));
    if (wet > 0.01) {
        vec3 v = normalize(cam.xyz - v_place);
        float t = cam.w * 0.6;
        vec3 wn = normalize(mix(n, vec3(0.012 * sin(w.x * 4.0 + t * 2.0), 0.012 * sin(w.y * 4.7 - t * 1.7), 1.0), pool));
        float f = 0.04 + 0.70 * pow(clamp(1.0 - dot(v, wn), 0.0, 1.0), 3.0);
        vec3 seen = mirror(reflect(-v, wn), mix(mix(0.55, 0.30, mud), 0.05, pool)) * mix(0.55, 1.0, sunny);
        // Muddy water takes the blue out of the sky. In wide puddles clouds drift by.
        seen = mix(seen, vec3(dot(seen, vec3(0.30, 0.50, 0.20))) * vec3(1.02, 1.0, 0.92), mix(0.72, 0.30, mud));
        float cloud = smoothstep(0.42, 0.72, texture(waves, w / 23.0 + cam.w * vec2(0.006, 0.004)).a);
        seen *= mix(1.0, 0.55 + 1.0 * cloud, mud * pool);
        float brim = smoothstep(0.52, 0.66, hollow);
        out_ = mix(out_, seen, clamp(f * wet * 0.35 + pool * (0.17 + f) * mix(1.0, 0.45 + 1.0 * brim, mud), 0.0, 0.85));
    }
    colour = vec4(finish(out_, v_place), 1.0);
}
