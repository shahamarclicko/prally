// River, ponds and rice fields. The bed is already painted when this is laid over it, so shallow water is truly clear.
// The river is measured along its own bends: metres across, and metres downstream. That is what makes it flow.
uniform sampler2D waves;
in vec3 v_place;
in vec3 v_normal;
in vec2 v_spot;
in vec4 v_mark;
out vec4 colour;

void main() {
    float t = cam.w;
    float runs = v_mark.a;
    float deep = v_mark.r * 4.0 - 1.0;
    float field = smoothstep(0.35, 0.5, v_mark.b) * (1.0 - runs);
    // The land is made of flat triangles and would cut the water off along straight lines. So the water ends a little
    // sooner, in a ragged line of its own that creeps up and down.
    float uneven = texture(waves, v_place.xy / 9.7).a + 0.35 * (texture(waves, v_place.xy / 2.9 + 0.6).a - 0.5);
    deep -= (0.03 + 0.14 * uneven + 0.018 * sin(t * 0.9 + uneven * 12.0)) * (1.0 - smoothstep(0.0, 0.24, deep)) * (1.0 - field);
    float over = v_mark.b * runs;
    vec2 w = v_place.xy;
    vec2 way = normalize(v_normal.xy + vec2(0.0, 0.0001));
    vec2 p = runs > 0.5 ? vec2((v_spot.x - 0.5) * 32.0, v_spot.y * 1024.0) : w;

    // The current is quick in the middle and slow along the banks. A pattern pulled along at different speeds would soon be
    // torn to shreds, so there are two of them. Each is carried a few metres, then starts afresh while the other one shows.
    float quick = mix(0.12, mix(2.5, 0.5, smoothstep(2.5, 9.0, abs(p.x))), runs);
    float beat = t / 2.8;
    vec2 part = fract(vec2(beat, beat + 0.5));
    vec2 fresh = floor(vec2(beat, beat + 0.5)) * 0.37;
    float turn = abs(part.x * 2.0 - 1.0);
    vec2 one = p - vec2(0.0, quick * 2.8 * (part.x - 0.5)), two = p - vec2(0.0, quick * 2.8 * (part.y - 0.5));
    vec4 a = mix(texture(waves, one * vec2(0.115, 0.082) + fresh.x), texture(waves, two * vec2(0.115, 0.082) + fresh.y + 0.5), turn);
    vec4 b = mix(texture(waves, one.yx * 0.27 + fresh.x), texture(waves, two.yx * 0.27 + fresh.y + 0.5), turn);
    vec4 c = texture(waves, p * 0.55 + vec2(0.05, -0.75 * mix(0.15, 1.0, runs)) * t);
    // Smooth slicks drift between ruffled water.
    float gust = texture(waves, (p - vec2(0.4, 1.3) * runs * t) / 43.0 + 0.13).a;
    float ruffled = smoothstep(0.30, 0.66, gust) * 0.8 + 0.4 + 0.35 * v_mark.g;
    vec2 s = ((a.xy - 0.5) * 1.15 + (b.yx - 0.5) * 0.75 + (c.xy - 0.5) * 0.40) * ruffled * mix(0.55, 1.0, runs) * smoothstep(-0.02, 0.35, deep);
    vec2 slope = runs > 0.5 ? s.x * vec2(way.y, -way.x) + s.y * way : s;
    vec3 v = normalize(cam.xyz - v_place);
    vec3 n = normalize(vec3(-slope, 1.0));
    float sunny = lit(v_place, vec3(0.0, 0.0, 1.0));

    // The water's own colour: green and light over the shallows, deep blue-green in the pools. Light falls through the
    // sides of the waves that face the sun.
    float thick = 1.0 - exp(-max(deep, 0.0) * (mix(0.80, 2.6, field) + 2.6 * over));
    vec3 body = mix(vec3(0.070, 0.270, 0.215), vec3(0.008, 0.096, 0.118), smoothstep(0.15, 1.6, deep));
    body = mix(body, vec3(0.115, 0.105, 0.060), field * 0.75);
    body *= 1.0 + 1.5 * dot(slope, sunward.xy);
    vec3 lamp = sunlight.rgb * (0.62 * sunny) + skylight.rgb;

    // The sky in it: blue, with clouds that drift by and break up on the waves.
    float f = 0.055 + 0.50 * pow(clamp(1.0 - dot(v, n), 0.0, 1.0), 2.2);
    float cloud = smoothstep(0.42, 0.74, texture(waves, (w - slope * 9.0) / 58.0 + t * vec2(0.0040, 0.0025)).a);
    vec3 sky = mix(vec3(0.24, 0.45, 0.78), vec3(1.00, 1.03, 1.06), cloud) * mix(0.70, 1.0, sunny);
    // The sun breaks into sparks, most of them where the water is ruffled.
    vec3 steep = normalize(vec3(-slope * 1.9, 1.0));
    float lean = max(dot(steep, normalize(v + sunward.xyz)), 0.0);
    float glint = (1.1 * pow(lean, 260.0) * smoothstep(0.45, 0.8, c.a) + 0.06 * pow(lean, 30.0)) * sunny;

    // Foam: a thin line that laps at the bank, white water where it falls over the edge of the road and around stones, and
    // pale threads that wander along with the current.
    float net = mix(texture(waves, one * vec2(0.25, 0.19) + fresh.x + 0.2).b, texture(waves, two * vec2(0.25, 0.19) + fresh.y + 0.7).b, turn);
    float lap = deep + 0.05 * sin(t * 1.5 + p.y * 0.55 + a.a * 5.0) + (b.a - 0.5) * 0.20;
    float foam = (1.0 - smoothstep(0.01, 0.11, lap)) * smoothstep(-0.10, 0.0, deep) * (0.25 - 0.21 * v_mark.b + 0.55 * net) * mix(0.35, 1.0, runs);
    float drawn = texture(waves, vec2(p.x * 0.31 + 0.02 * sin(p.y * 0.4), (p.y - 3.4 * t) * 0.075)).b;
    float torn = net * 0.55 + drawn * 0.60 + (a.a - 0.5) * 0.5;
    foam = max(foam, 0.95 * smoothstep(1.02, 1.42, torn + v_mark.g * 0.95) * smoothstep(0.0, 0.08, deep));
    float thread = texture(waves, vec2(p.x * 0.075 + 0.13 * a.a, (p.y - 1.9 * t) * 0.021)).b;
    foam = max(foam, 0.34 * runs * smoothstep(0.30, 0.90, thread) * smoothstep(0.50, 0.72, gust) * smoothstep(0.2, 0.7, deep));
    foam *= mix(1.0, 0.25, field);

    float alpha = 1.0 - (1.0 - thick) * (1.0 - f);
    vec3 rgb = body * lamp * thick * (1.0 - f) + sky * f + sunlight.rgb * glint;
    // Over the road it is too thin to hide anything. Ripples drawn out by the current, light on one side and dark on the
    // other, show that it runs.
    vec2 r1 = texture(waves, vec2(p.x * 0.40 + 0.03 * sin(p.y * 0.7), (p.y - 3.2 * t) * 0.115)).xy - 0.5, r2 = texture(waves, vec2(p.x * 0.23 + 0.4, (p.y - 2.3 * t) * 0.070)).xy - 0.5;
    float ripple = (r1.x + r1.y * 0.4 + r2.x * 0.8) * over * smoothstep(0.0, 0.12, deep);
    alpha += (1.0 - alpha) * clamp(-ripple * 0.45, 0.0, 0.4);
    rgb += lamp * max(ripple, 0.0) * 0.62;
    alpha = max(alpha, clamp(ripple * 0.62, 0.0, 0.6));
    rgb = mix(rgb, vec3(0.82, 0.86, 0.84) * (sunlight.rgb * sunny * 0.75 + skylight.rgb), foam);
    alpha = mix(alpha, 1.0, foam);
    float edge = mix(smoothstep(0.0, 0.05, deep), smoothstep(-0.06, 0.02, deep), field);
    colour = vec4(finish(rgb / max(alpha, 0.04), v_place), 1.0) * (alpha * edge);
}
