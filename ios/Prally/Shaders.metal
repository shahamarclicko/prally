// Made by ios/shaders.py from the folder shaders. Change those files, not this one.
#pragma clang diagnostic ignored "-Wmissing-prototypes"
#include <metal_stdlib>
#include <simd/simd.h>
using namespace metal;

// depth, where
struct Frame_depth_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct depth_vert_out
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
    float3 v_more [[user(locn5)]];
    float4 gl_Position [[position]];
};

struct depth_vert_in
{
    float3 a_place [[attribute(0)]];
    float3 a_normal [[attribute(1)]];
    float2 a_spot [[attribute(2)]];
    float4 a_mark [[attribute(3)]];
    float4 i_x [[attribute(4)]];
    float4 i_y [[attribute(5)]];
    float4 i_z [[attribute(6)]];
    float4 i_tint [[attribute(7)]];
    float3 i_more [[attribute(8)]];
};

static inline __attribute__((always_inline))
float2 lean_depth_vert(thread const float& u, thread const float& t)
{
    float fold = smoothstep(0.300000011920928955078125, 0.949999988079071044921875, sin((t * 0.829999983310699462890625) + (2.0 * sin(t * 0.37000000476837158203125)))) * smoothstep(0.300000011920928955078125, 0.63999998569488525390625, u);
    return float2((((0.62000000476837158203125 * u) * sin((t * 2.900000095367431640625) - (u * 3.2000000476837158203125))) + ((0.300000011920928955078125 * u) * sin(((t * 5.30000019073486328125) - (u * 6.0)) + 1.2999999523162841796875))) + ((1.75 * fold) * fast::clamp(3.0 * sin((t * 0.4099999964237213134765625) + 1.0), -1.0, 1.0)), ((0.37999999523162841796875 * u) * sin(((t * 2.2999999523162841796875) + 2.0) - (u * 2.7000000476837158203125))) + (0.449999988079071044921875 * fold));
}

static inline __attribute__((always_inline))
float2 turned_depth_vert(thread const float2& v, thread const float& a)
{
    float s = sin(a);
    float c = cos(a);
    return float2((v.x * c) - (v.y * s), (v.x * s) + (v.y * c));
}

static inline __attribute__((always_inline))
void dance_depth_vert(thread float3& p, thread float3& n, thread float3& i_more, thread float4& a_mark, constant Frame_depth_vert& _410)
{
    float t = (_410.cam.w * 1.14999997615814208984375) + (((-i_more.x) - 100.0) * 37.0);
    float arm = (a_mark.z * 2.0) - 1.0;
    bool body = abs(arm) < 0.00999999977648258209228515625;
    float _440;
    if (body)
    {
        _440 = p.z;
    }
    else
    {
        _440 = 3.75;
    }
    float high = _440;
    float left = fast::max(high - 0.300000011920928955078125, 0.0);
    float step_ = 0.7599999904632568359375;
    float3 at = float3(0.0, 0.0, fast::min(high, 0.300000011920928955078125));
    for (int i = 0; i < 7; i++)
    {
        float len = fast::min(left, step_);
        float param = ((float(i) * step_) + (len * 0.5)) / 5.400000095367431640625;
        float param_1 = t;
        float2 a = lean_depth_vert(param, param_1);
        at += (float3(sin(a.x), cos(a.x) * sin(a.y), cos(a.x) * cos(a.y)) * len);
        left -= len;
    }
    float param_2 = fast::max(high - 0.300000011920928955078125, 0.0) / 5.400000095367431640625;
    float param_3 = t;
    float2 a_1 = lean_depth_vert(param_2, param_3);
    float3 up = float3(sin(a_1.x), cos(a_1.x) * sin(a_1.y), cos(a_1.x) * cos(a_1.y));
    float3 right = fast::normalize(float3(cos(a_1.x), 0.0, -sin(a_1.x)));
    float3 ahead = cross(up, right);
    float3 q = float3(p.xy, 0.0);
    float3 m = n;
    if (!body)
    {
        float side = sign(arm);
        float b = ((side * abs(arm)) * ((0.75 * sin((t * 6.099999904632568359375) + (side * 1.39999997615814208984375))) - (0.449999988079071044921875 * sin((t * 1.89999997615814208984375) + side)))) + (side * 0.119999997317790985107421875);
        float2 param_4 = float2(p.x, p.z - 3.75);
        float param_5 = b;
        q = float3(turned_depth_vert(param_4, param_5), p.y).xzy;
        float2 param_6 = float2(n.x, n.z);
        float param_7 = b;
        m = float3(turned_depth_vert(param_6, param_7), n.y).xzy;
    }
    p = ((at + (right * q.x)) + (ahead * q.y)) + (up * q.z);
    n = ((right * m.x) + (ahead * m.y)) + (up * m.z);
}

static inline __attribute__((always_inline))
void walk_depth_vert(thread float3& p, thread float3& n, thread float3& i_more, thread float4& a_mark)
{
    float k = (-i_more.x) - 1.0;
    float stride = floor(k) / 31.0;
    float step_ = fract(k) * 6.283199787139892578125;
    float code = floor((a_mark.z * 255.0) + 0.5);
    float part = floor(code / 36.0);
    float w = (code - (part * 36.0)) / 35.0;
    float2 root = float2((a_mark.x * 3.0) - 1.5, a_mark.y * 2.0);
    if (part < 0.5)
    {
        return;
    }
    if (part < 1.5)
    {
        float low = fract(i_more.y);
        float look = (floor(i_more.y) / 31.5) - 1.0;
        float a = ((-1.7000000476837158203125) * low) * w;
        float b = (((-0.699999988079071044921875) * look) * w) * (1.0 - (0.4000000059604644775390625 * low));
        float2 param = p.yz - root;
        float param_1 = a;
        float2 _171 = (root + turned_depth_vert(param, param_1)) + ((float2(0.100000001490116119384765625, -0.100000001490116119384765625) * low) * w);
        p.y = _171.x;
        p.z = _171.y;
        float2 param_2 = n.yz;
        float param_3 = a;
        float2 _181 = turned_depth_vert(param_2, param_3);
        n.y = _181.x;
        n.z = _181.y;
        float2 param_4 = p.xy - float2(0.0, root.x);
        float param_5 = b;
        float2 _200 = turned_depth_vert(param_4, param_5) + float2(0.0, root.x);
        p.x = _200.x;
        p.y = _200.y;
        float2 param_6 = n.xy;
        float param_7 = b;
        float2 _210 = turned_depth_vert(param_6, param_7);
        n.x = _210.x;
        n.y = _210.y;
    }
    else
    {
        if (part < 2.5)
        {
            float2 param_8 = p.xz - float2(0.0, root.y);
            float param_9 = i_more.z * w;
            float2 _237 = turned_depth_vert(param_8, param_9) + float2(0.0, root.y);
            p.x = _237.x;
            p.z = _237.y;
            float2 param_10 = n.xz;
            float param_11 = i_more.z * w;
            float2 _250 = turned_depth_vert(param_10, param_11);
            n.x = _250.x;
            n.z = _250.y;
        }
        else
        {
            float _261;
            if (part < 3.5)
            {
                _261 = 1.57079994678497314453125;
            }
            else
            {
                float _269;
                if (part < 4.5)
                {
                    _269 = 4.712399959564208984375;
                }
                else
                {
                    _269 = (part < 5.5) ? 0.0 : 3.1415998935699462890625;
                }
                _261 = _269;
            }
            float turn = step_ + _261;
            float a_1 = ((0.37999999523162841796875 * stride) * sin(turn)) * w;
            float2 param_12 = p.yz - root;
            float param_13 = a_1;
            float2 _300 = root + turned_depth_vert(param_12, param_13);
            p.y = _300.x;
            p.z = _300.y;
            p.z += ((((0.12999999523162841796875 * stride) * fast::max(cos(turn), 0.0)) * w) * w);
            float2 param_14 = n.yz;
            float param_15 = a_1;
            float2 _325 = turned_depth_vert(param_14, param_15);
            n.y = _325.x;
            n.z = _325.y;
        }
    }
}

vertex depth_vert_out depth_vert(depth_vert_in in [[stage_in]], constant Frame_depth_vert& _410 [[buffer(13)]])
{
    depth_vert_out out = {};
    float3 place = in.a_place;
    float3 normal = in.a_normal;
    out.v_mark = in.a_mark;
    out.v_more = in.i_more;
    if (in.i_more.x < (-50.0))
    {
        float3 param = place;
        float3 param_1 = normal;
        dance_depth_vert(param, param_1, in.i_more, in.a_mark, _410);
        place = param;
        normal = param_1;
        out.v_more = float3(0.0);
    }
    else
    {
        if (in.i_more.x < 0.0)
        {
            float3 param_2 = place;
            float3 param_3 = normal;
            walk_depth_vert(param_2, param_3, in.i_more, in.a_mark);
            place = param_2;
            normal = param_3;
            out.v_more = float3(0.0);
            out.v_mark = float4(0.0, 0.0500000007450580596923828125, 0.0, in.a_mark.w);
        }
    }
    float4 p = float4(place, 1.0);
    float3 at = float3(dot(in.i_x, p), dot(in.i_y, p), dot(in.i_z, p));
    out.v_place = at;
    out.v_normal = fast::normalize(float3(dot(in.i_x.xyz, normal), dot(in.i_y.xyz, normal), dot(in.i_z.xyz, normal)));
    out.v_spot = in.a_spot;
    out.v_tint = in.i_tint;
    out.gl_Position = _410.sun * float4(at, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// depth, what colour
struct Frame_depth_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

fragment void depth_frag()
{
    float4 colour;
    colour = float4(1.0);
}

// depthleaf, where
struct Frame_depthleaf_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct depthleaf_vert_out
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
    float3 v_more [[user(locn5)]];
    float4 gl_Position [[position]];
};

struct depthleaf_vert_in
{
    float3 a_place [[attribute(0)]];
    float3 a_normal [[attribute(1)]];
    float2 a_spot [[attribute(2)]];
    float4 a_mark [[attribute(3)]];
    float4 i_x [[attribute(4)]];
    float4 i_y [[attribute(5)]];
    float4 i_z [[attribute(6)]];
    float4 i_tint [[attribute(7)]];
    float3 i_more [[attribute(8)]];
};

vertex depthleaf_vert_out depthleaf_vert(depthleaf_vert_in in [[stage_in]], constant Frame_depthleaf_vert& _53 [[buffer(13)]])
{
    depthleaf_vert_out out = {};
    float3 place = in.a_place;
    float3 normal = in.a_normal;
    out.v_mark = in.a_mark;
    out.v_more = in.i_more;
    float4 p = float4(place, 1.0);
    float3 at = float3(dot(in.i_x, p), dot(in.i_y, p), dot(in.i_z, p));
    float t = ((((_53.cam.w * 1.7000000476837158203125) + (in.i_x.w * 0.37000000476837158203125)) + (in.i_y.w * 0.23000000417232513427734375)) + (in.a_place.x * 0.60000002384185791015625)) + (in.a_place.y * 0.5);
    if (in.i_more.x >= 0.0)
    {
        at += (float3((0.100000001490116119384765625 * sin(t)) + (0.0500000007450580596923828125 * sin(t * 2.7000000476837158203125)), (0.07999999821186065673828125 * cos(t * 0.829999983310699462890625)) + (0.039999999105930328369140625 * sin(t * 3.099999904632568359375)), 0.0500000007450580596923828125 * sin(t * 1.2999999523162841796875)) * in.a_mark.z);
    }
    out.v_place = at;
    out.v_normal = fast::normalize(float3(dot(in.i_x.xyz, normal), dot(in.i_y.xyz, normal), dot(in.i_z.xyz, normal)));
    out.v_spot = in.a_spot;
    out.v_tint = in.i_tint;
    out.gl_Position = _53.sun * float4(at, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// depthleaf, what colour
struct Frame_depthleaf_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct depthleaf_frag_in
{
    float2 v_spot [[user(locn2)]];
};

fragment void depthleaf_frag(depthleaf_frag_in in [[stage_in]], texture2d<float> leaves [[texture(7)]], sampler leavesSmplr [[sampler(7)]])
{
    float4 colour;
    float2 dx = dfdx(in.v_spot) * float2(2048.0, 1536.0);
    float2 dy = dfdy(in.v_spot) * float2(2048.0, 1536.0);
    if ((leaves.sample(leavesSmplr, in.v_spot).w * (1.0 + (0.1599999964237213134765625 * log2(fast::max(fast::max(dot(dx, dx), dot(dy, dy)), 1.0))))) < 0.4199999868869781494140625)
    {
        discard_fragment();
    }
    colour = float4(1.0);
}

// ground, where
struct Frame_ground_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct ground_vert_out
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 gl_Position [[position]];
};

struct ground_vert_in
{
    float3 a_place [[attribute(0)]];
    float3 a_normal [[attribute(1)]];
    float2 a_spot [[attribute(2)]];
    float4 a_mark [[attribute(3)]];
};

vertex ground_vert_out ground_vert(ground_vert_in in [[stage_in]], constant Frame_ground_vert& _36 [[buffer(13)]])
{
    ground_vert_out out = {};
    out.v_place = in.a_place;
    out.v_normal = in.a_normal;
    out.v_spot = in.a_spot;
    out.v_mark = in.a_mark;
    out.gl_Position = _36.eye * float4(in.a_place, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// ground, what colour
struct Frame_ground_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct ground_frag_out
{
    float4 colour [[color(0)]];
};

struct ground_frag_in
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
};

static inline __attribute__((always_inline))
float over_ground_frag(thread const float& amount, thread const float& high, thread const float& low, thread const float& soft)
{
    return smoothstep(-soft, soft, ((amount * 2.0) - 1.0) + ((high - low) * 0.89999997615814208984375));
}

static inline __attribute__((always_inline))
float hump_ground_frag(thread const float& x)
{
    return exp((-x) * x);
}

static inline __attribute__((always_inline))
float lit_ground_frag(thread const float3& at, thread const float3& n, constant Frame_ground_frag& _45, depth2d<float> shade, sampler shadeSmplr)
{
    float3 p = ((_45.sun * float4(at + (n * 0.0900000035762786865234375), 1.0)).xyz * 0.5) + float3(0.5);
    p.y = 1.0 - p.y;
    float2 edge = fast::min(p.xy, float2(1.0) - p.xy);
    float inside = smoothstep(0.0, 0.0599999986588954925537109375, fast::min(edge.x, edge.y));
    bool _95 = inside <= 0.0;
    bool _103;
    if (!_95)
    {
        _103 = p.z > 1.0;
    }
    else
    {
        _103 = _95;
    }
    if (_103)
    {
        return 1.0;
    }
    float3 _123 = float3(p.xy + float2(-0.0006196289323270320892333984375, -0.00026367188547737896442413330078125), p.z);
    float3 _136 = float3(p.xy + float2(0.00026367188547737896442413330078125, -0.0006196289323270320892333984375), p.z);
    float3 _150 = float3(p.xy + float2(0.0006196289323270320892333984375, 0.00026367188547737896442413330078125), p.z);
    float3 _163 = float3(p.xy + float2(-0.00026367188547737896442413330078125, 0.0006196289323270320892333984375), p.z);
    float3 _174 = float3(p.xy, p.z);
    float s = (((shade.sample_compare(shadeSmplr, _123.xy, _123.z) + shade.sample_compare(shadeSmplr, _136.xy, _136.z)) + shade.sample_compare(shadeSmplr, _150.xy, _150.z)) + shade.sample_compare(shadeSmplr, _163.xy, _163.z)) + shade.sample_compare(shadeSmplr, _174.xy, _174.z);
    return mix(1.0, s * 0.20000000298023223876953125, inside * _45.sunward.w);
}

static inline __attribute__((always_inline))
float3 around_ground_frag(thread const float3& n, constant Frame_ground_frag& _45)
{
    return mix(_45.bounce.xyz, _45.skylight.xyz, float3((n.z * 0.5) + 0.5));
}

static inline __attribute__((always_inline))
float3 mirror_ground_frag(thread const float3& r, thread const float& rough, constant Frame_ground_frag& _45)
{
    float up = r.z;
    float3 high = mix(float3(0.800000011920928955078125, 0.89999997615814208984375, 1.0499999523162841796875), float3(0.23999999463558197021484375, 0.4199999868869781494140625, 0.7799999713897705078125), float3(smoothstep(0.100000001490116119384765625, 0.949999988079071044921875, up)));
    float cloud = smoothstep(0.3499999940395355224609375, 0.75, (sin(((r.x * 3.099999904632568359375) + (r.y * 1.7000000476837158203125)) + 0.60000002384185791015625) * 0.5) + 0.5) * smoothstep(0.1500000059604644775390625, 0.5, up);
    high = mix(high, float3(1.14999997615814208984375, 1.12000000476837158203125, 1.08000004291534423828125), float3(cloud * 0.550000011920928955078125));
    float3 low = mix(float3(0.100000001490116119384765625, 0.119999997317790985107421875, 0.0500000007450580596923828125), float3(0.3400000035762786865234375, 0.25, 0.1599999964237213134765625), float3(1.0 - smoothstep(-0.60000002384185791015625, -0.0500000007450580596923828125, up)));
    float edge = 0.02999999932944774627685546875 + (rough * 0.5);
    float3 c = mix(low, high, float3(smoothstep(0.100000001490116119384765625 - edge, 0.100000001490116119384765625 + edge, up)));
    float s = fast::max(dot(r, _45.sunward.xyz), 0.0);
    return c + (_45.sunlight.xyz * (powr(s, mix(900.0, 24.0, rough)) * mix(9.0, 0.5, rough)));
}

static inline __attribute__((always_inline))
float3 finish_ground_frag(thread float3& c, thread const float3& at, constant Frame_ground_frag& _45)
{
    c = mix(c, _45.haze.xyz * 0.62000000476837158203125, float3(0.4199999868869781494140625 * smoothstep(1.5, 11.0, _45.hero.z - at.z)));
    float off = smoothstep(_45.hero.w * 0.550000011920928955078125, _45.hero.w * 1.89999997615814208984375, length(at.xy - _45.hero.xy));
    float grey = dot(c, float3(0.2125999927520751953125, 0.715200006961822509765625, 0.072200000286102294921875));
    c = mix(c, float3(grey), float3(0.180000007152557373046875 * off)) * (1.0 - (0.300000011920928955078125 * off));
    c = mix(c, _45.haze.xyz, float3(_45.haze.w * smoothstep(42.0, 120.0, length(at - _45.cam.xyz))));
    c = (c * ((c * 2.5099999904632568359375) + float3(0.02999999932944774627685546875))) / ((c * ((c * 2.4300000667572021484375) + float3(0.589999973773956298828125))) + float3(0.14000000059604644775390625));
    return powr(fast::clamp(c, float3(0.0), float3(1.0)), float3(0.4545454680919647216796875));
}

fragment ground_frag_out ground_frag(ground_frag_in in [[stage_in]], constant Frame_ground_frag& _45 [[buffer(13)]], texture2d<float> grass [[texture(0)]], texture2d<float> meadow [[texture(1)]], texture2d<float> dirt [[texture(2)]], texture2d<float> rough [[texture(3)]], texture2d<float> waves [[texture(10)]], texture2d<float> map [[texture(11)]], depth2d<float> shade [[texture(12)]], sampler grassSmplr [[sampler(0)]], sampler meadowSmplr [[sampler(1)]], sampler dirtSmplr [[sampler(2)]], sampler roughSmplr [[sampler(3)]], sampler wavesSmplr [[sampler(10)]], sampler mapSmplr [[sampler(11)]], sampler shadeSmplr [[sampler(12)]])
{
    ground_frag_out out = {};
    float2 w = in.v_place.xy;
    float4 m = map.sample(mapSmplr, ((w - float2(-80.0, -152.0)) / float2(520.0, 416.0)));
    float d = m.x * 24.0;
    float4 g = grass.sample(grassSmplr, (w / float2(12.0)));
    float4 e = meadow.sample(meadowSmplr, ((w / float2(12.0)) + float2(0.37000000476837158203125)));
    float4 r = rough.sample(roughSmplr, ((w / float2(8.0)) + float2(0.20999999344348907470703125)));
    float4 c = dirt.sample(dirtSmplr, (w / float2(9.0)));
    float on = step(0.25, in.v_mark.x);
    float pale = (in.v_mark.x * 2.0) - 1.0;
    float broad = meadow.sample(meadowSmplr, (w / float2(71.0))).y - 0.4799999892711639404296875;
    float mid = rough.sample(roughSmplr, (w / float2(33.0))).x - 0.4600000083446502685546875;
    float loose = dirt.sample(dirtSmplr, ((w / float2(27.0)) + float2(0.4000000059604644775390625))).x - 0.680000007152557373046875;
    float dry = fast::clamp(m.w + (broad * 0.5), 0.0, 1.0);
    float param = dry;
    float param_1 = e.w;
    float param_2 = g.w;
    float param_3 = 0.550000011920928955078125;
    float4 green = mix(g, e, float4(over_ground_frag(param, param_1, param_2, param_3)));
    float4 _575 = green;
    float3 _577 = _575.xyz * ((1.0 + (broad * 0.550000011920928955078125)) + (mid * 0.449999988079071044921875));
    green.x = _577.x;
    green.y = _577.y;
    green.z = _577.z;
    float verge = 1.0 - smoothstep(7.19999980926513671875, 9.3999996185302734375, (d + (mid * 5.0)) + (loose * 3.0));
    float param_4 = verge;
    float param_5 = r.w + 0.1500000059604644775390625;
    float param_6 = green.w;
    float param_7 = 0.3400000035762786865234375;
    float k = over_ground_frag(param_4, param_5, param_6, param_7);
    float4 _613 = green;
    float3 _615 = _613.xyz * float3(0.86000001430511474609375, 0.89999997615814208984375, 0.920000016689300537109375);
    green.x = _615.x;
    green.y = _615.y;
    green.z = _615.z;
    float3 col = mix(green.xyz, r.xyz * (1.0 + (broad * 0.5)), float3(k));
    float high = mix(green.w, r.w, k);
    float shore = fast::max(1.0 - smoothstep(-1.0499999523162841796875, -0.25, (in.v_place.z + ((r.w - 0.1500000059604644775390625) * 1.60000002384185791015625)) + (mid * 1.2000000476837158203125)), (1.0 - on) * in.v_mark.z);
    float steep = 1.0 - smoothstep(0.60000002384185791015625, 0.7799999713897705078125, (in.v_normal.z - ((r.w - 0.1500000059604644775390625) * 0.5)) + (mid * 0.1500000059604644775390625));
    float param_8 = shore;
    float param_9 = r.w + 0.25;
    float param_10 = high;
    float param_11 = 0.300000011920928955078125;
    float param_12 = steep;
    float param_13 = r.w + 0.300000011920928955078125;
    float param_14 = high;
    float param_15 = 0.300000011920928955078125;
    k = fast::max(over_ground_frag(param_8, param_9, param_10, param_11), over_ground_frag(param_12, param_13, param_14, param_15) * 0.85000002384185791015625);
    float3 sand = mix(c.xyz * float3(1.019999980926513671875, 1.41999995708465576171875, 1.9500000476837158203125), r.xyz * float3(1.89999997615814208984375, 2.2999999523162841796875, 3.099999904632568359375), float3(0.3499999940395355224609375));
    col = mix(col, mix(r.xyz * float3(1.25, 1.4500000476837158203125, 1.89999997615814208984375), sand, float3(shore)) * (1.0 + (broad * 0.60000002384185791015625)), float3(k));
    high = mix(high, r.w, k);
    float road = 1.0 - smoothstep(5.69999980926513671875, 7.30000019073486328125, (d + (mid * 2.599999904632568359375)) + (loose * 2.2000000476837158203125));
    float param_16 = road;
    float param_17 = c.w + 0.4199999868869781494140625;
    float param_18 = high;
    float param_19 = 0.300000011920928955078125;
    float q = over_ground_frag(param_16, param_17, param_18, param_19);
    float stony = on * in.v_mark.z;
    float3 _774;
    if (pale < 0.5)
    {
        _774 = mix(float3(0.89999997615814208984375, 0.689999997615814208984375, 0.699999988079071044921875), float3(0.89999997615814208984375, 0.819999992847442626953125, 0.7599999904632568359375), float3(pale * 2.0));
    }
    else
    {
        _774 = mix(float3(0.89999997615814208984375, 0.819999992847442626953125, 0.7599999904632568359375), float3(1.12000000476837158203125, 1.41999995708465576171875, 1.7999999523162841796875), float3((pale * 2.0) - 1.0));
    }
    float3 earth = c.xyz * _774;
    float3 gravel = float3(0.37000000476837158203125, 0.3350000083446502685546875, 0.2849999964237213134765625) * (0.449999988079071044921875 + (0.949999988079071044921875 * ((r.x * 1.2999999523162841796875) + (c.x * 0.85000002384185791015625))));
    float3 clay = mix(earth, gravel, float3(stony * smoothstep(0.100000001490116119384765625, 0.75, (0.550000011920928955078125 + (mid * 1.7999999523162841796875)) + ((r.w - 0.1500000059604644775390625) * 2.2000000476837158203125)))) * ((1.0 + (mid * 0.75)) + (loose * 1.10000002384185791015625));
    float side = (in.v_spot.x - 0.5) * 24.0;
    float along = in.v_spot.y * 1371.0;
    float3 streak = dirt.sample(dirtSmplr, float2(side * 0.20999999344348907470703125, along * 0.010999999940395355224609375)).xyz;
    clay = mix(clay, clay * (0.36000001430511474609375 + ((0.949999988079071044921875 * streak.y) / 0.519999980926513671875)), float3((0.62000000476837158203125 * on) * (1.0 - smoothstep(5.0, 7.400000095367431640625, d))));
    float param_20 = (d - 1.5499999523162841796875) / 0.550000011920928955078125;
    float param_21 = (d - 3.5) / 0.699999988079071044921875;
    float rut = hump_ground_frag(param_20) + (0.550000011920928955078125 * hump_ground_frag(param_21));
    clay *= (1.0 - ((rut * (0.2700000107288360595703125 + (0.100000001490116119384765625 * loose))) * (1.0 - (0.4000000059604644775390625 * stony))));
    clay *= (1.0 - (0.12999999523162841796875 * smoothstep(4.19999980926513671875, 6.599999904632568359375, d)));
    float blob = waves.sample(wavesSmplr, (float2(side * 0.0949999988079071044921875, along * 0.034000001847743988037109375) + float2(0.300000011920928955078125))).w;
    float mud = on * smoothstep(0.4199999868869781494140625, 0.519999980926513671875, ((in.v_mark.y + ((blob - 0.5) * 0.550000011920928955078125)) + ((c.w - 0.23000000417232513427734375) * 0.800000011920928955078125)) + ((r.w - 0.15399999916553497314453125) * 0.5));
    float churn = 0.0;
    float2 tilt = float2(0.0);
    if (mud > 0.00999999977648258209228515625)
    {
        float2 f = float2(((side * 0.36000001430511474609375) + (0.10999999940395355224609375 * sin(along * 0.20999999344348907470703125))) + (0.0599999986588954925537109375 * sin(along * 0.5299999713897705078125)), along * 0.05200000107288360595703125);
        float furrow = dirt.sample(dirtSmplr, f).w;
        tilt = float2(dirt.sample(dirtSmplr, (f + float2(0.014999999664723873138427734375, 0.0))).w - furrow, 0.4000000059604644775390625 * (dirt.sample(dirtSmplr, (f + float2(0.0, 0.014999999664723873138427734375))).w - furrow));
        churn = fast::clamp(((furrow - 0.23000000417232513427734375) * 6.0) + ((c.w - 0.23000000417232513427734375) * 3.0), -1.0, 1.0);
        clay = mix(clay, (c.xyz * float3(0.185000002384185791015625, 0.20499999821186065673828125, 0.23999999463558197021484375)) * (1.0 + (0.60000002384185791015625 * churn)), float3(mud));
    }
    col = mix(col, clay, float3(q));
    float hollow = (((((m.z * 0.519999980926513671875) + (rut * 0.2700000107288360595703125)) - (c.w * 0.4199999868869781494140625)) + (mid * 0.60000002384185791015625)) - (0.100000001490116119384765625 * smoothstep(3.0, 6.0, d))) - (0.300000011920928955078125 * stony);
    hollow = mix(hollow, (0.5299999713897705078125 + ((blob - 0.60000002384185791015625) * 1.5)) - (churn * 0.0500000007450580596923828125), mud);
    float wet = fast::max(smoothstep(0.2599999904632568359375, 0.5, hollow), mud * 0.699999988079071044921875) * q;
    float pool = smoothstep(0.5, 0.560000002384185791015625, hollow) * q;
    float under = (-1.5) - in.v_place.z;
    float soaked = smoothstep(-0.4199999868869781494140625, -0.039999999105930328369140625, under + ((r.w - 0.1500000059604644775390625) * 0.5));
    col *= ((1.0 - ((0.4199999868869781494140625 * wet) * (1.0 - mud))) - (0.180000007152557373046875 * pool));
    col *= mix(1.0, 0.5, fast::max(soaked, (1.0 - on) * smoothstep(0.550000011920928955078125, 0.949999988079071044921875, in.v_mark.z)));
    wet = fast::max(wet, (soaked * (1.0 - smoothstep(0.0, 0.0500000007450580596923828125, under))) * 0.5);
    pool *= (1.0 - soaked);
    float3 n = fast::normalize(in.v_normal);
    float2 right = fast::normalize(float2(dfdx(in.v_spot.x), dfdy(in.v_spot.x)) + float2(9.9999997473787516355514526367188e-06));
    n = fast::normalize(n + ((float3((tilt.x * right.x) - (tilt.y * right.y), (tilt.x * right.y) + (tilt.y * right.x), 0.0) * ((mud * q) * (1.0 - pool))) * (-2.599999904632568359375)));
    float3 param_22 = in.v_place;
    float3 param_23 = n;
    float sunny = lit_ground_frag(param_22, param_23, _45, shade, shadeSmplr);
    float flat_ = fast::max(_45.sunward.z, 0.20000000298023223876953125);
    float face = fast::max(dot(n, _45.sunward.xyz), 0.0) / flat_;
    float3 param_24 = n;
    float3 light = (_45.sunlight.xyz * ((flat_ * mix(face, 1.0, pool)) * sunny)) + ((around_ground_frag(param_24, _45) * m.y) * in.v_mark.w);
    if (under > 0.0)
    {
        float net = fast::min(waves.sample(wavesSmplr, ((w / float2(3.099999904632568359375)) + (float2(0.0500000007450580596923828125, 0.0309999994933605194091796875) * _45.cam.w))).z, waves.sample(wavesSmplr, (((w / float2(2.7000000476837158203125)) - (float2(0.037000000476837158203125, 0.054999999701976776123046875) * _45.cam.w)) + float2(0.4000000059604644775390625))).z);
        light += (_45.sunlight.xyz * ((((net * sunny) * 1.5) * exp((-under) * 1.2999999523162841796875)) * smoothstep(0.0, 0.100000001490116119384765625, under)));
    }
    float3 out_ = col * light;
    if (under > 0.0)
    {
        out_ *= exp(float3(1.35000002384185791015625, 0.3400000035762786865234375, 0.4000000059604644775390625) * (-under));
    }
    if (wet > 0.00999999977648258209228515625)
    {
        float3 v = fast::normalize(_45.cam.xyz - in.v_place);
        float t = _45.cam.w * 0.60000002384185791015625;
        float3 wn = fast::normalize(mix(n, float3(0.01200000010430812835693359375 * sin((w.x * 4.0) + (t * 2.0)), 0.01200000010430812835693359375 * sin((w.y * 4.69999980926513671875) - (t * 1.7000000476837158203125)), 1.0), float3(pool)));
        float f_1 = 0.039999999105930328369140625 + (0.699999988079071044921875 * powr(fast::clamp(1.0 - dot(v, wn), 0.0, 1.0), 3.0));
        float3 param_25 = reflect(-v, wn);
        float param_26 = mix(mix(0.550000011920928955078125, 0.300000011920928955078125, mud), 0.0500000007450580596923828125, pool);
        float3 seen = mirror_ground_frag(param_25, param_26, _45) * mix(0.550000011920928955078125, 1.0, sunny);
        seen = mix(seen, float3(dot(seen, float3(0.300000011920928955078125, 0.5, 0.20000000298023223876953125))) * float3(1.019999980926513671875, 1.0, 0.920000016689300537109375), float3(mix(0.7200000286102294921875, 0.300000011920928955078125, mud)));
        float cloud = smoothstep(0.4199999868869781494140625, 0.7200000286102294921875, waves.sample(wavesSmplr, ((w / float2(23.0)) + (float2(0.006000000052154064178466796875, 0.0040000001899898052215576171875) * _45.cam.w))).w);
        seen *= mix(1.0, 0.550000011920928955078125 + (1.0 * cloud), mud * pool);
        float brim = smoothstep(0.519999980926513671875, 0.660000026226043701171875, hollow);
        out_ = mix(out_, seen, float3(fast::clamp(((f_1 * wet) * 0.3499999940395355224609375) + ((pool * (0.17000000178813934326171875 + f_1)) * mix(1.0, 0.449999988079071044921875 + (1.0 * brim), mud)), 0.0, 0.85000002384185791015625)));
    }
    float3 param_27 = out_;
    float3 param_28 = in.v_place;
    float3 _1419 = finish_ground_frag(param_27, param_28, _45);
    out.colour = float4(_1419, 1.0);
    return out;
}

// props, where
struct Frame_props_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct props_vert_out
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
    float3 v_more [[user(locn5)]];
    float4 gl_Position [[position]];
};

struct props_vert_in
{
    float3 a_place [[attribute(0)]];
    float3 a_normal [[attribute(1)]];
    float2 a_spot [[attribute(2)]];
    float4 a_mark [[attribute(3)]];
    float4 i_x [[attribute(4)]];
    float4 i_y [[attribute(5)]];
    float4 i_z [[attribute(6)]];
    float4 i_tint [[attribute(7)]];
    float3 i_more [[attribute(8)]];
};

static inline __attribute__((always_inline))
float2 lean_props_vert(thread const float& u, thread const float& t)
{
    float fold = smoothstep(0.300000011920928955078125, 0.949999988079071044921875, sin((t * 0.829999983310699462890625) + (2.0 * sin(t * 0.37000000476837158203125)))) * smoothstep(0.300000011920928955078125, 0.63999998569488525390625, u);
    return float2((((0.62000000476837158203125 * u) * sin((t * 2.900000095367431640625) - (u * 3.2000000476837158203125))) + ((0.300000011920928955078125 * u) * sin(((t * 5.30000019073486328125) - (u * 6.0)) + 1.2999999523162841796875))) + ((1.75 * fold) * fast::clamp(3.0 * sin((t * 0.4099999964237213134765625) + 1.0), -1.0, 1.0)), ((0.37999999523162841796875 * u) * sin(((t * 2.2999999523162841796875) + 2.0) - (u * 2.7000000476837158203125))) + (0.449999988079071044921875 * fold));
}

static inline __attribute__((always_inline))
float2 turned_props_vert(thread const float2& v, thread const float& a)
{
    float s = sin(a);
    float c = cos(a);
    return float2((v.x * c) - (v.y * s), (v.x * s) + (v.y * c));
}

static inline __attribute__((always_inline))
void dance_props_vert(thread float3& p, thread float3& n, thread float3& i_more, thread float4& a_mark, constant Frame_props_vert& _410)
{
    float t = (_410.cam.w * 1.14999997615814208984375) + (((-i_more.x) - 100.0) * 37.0);
    float arm = (a_mark.z * 2.0) - 1.0;
    bool body = abs(arm) < 0.00999999977648258209228515625;
    float _440;
    if (body)
    {
        _440 = p.z;
    }
    else
    {
        _440 = 3.75;
    }
    float high = _440;
    float left = fast::max(high - 0.300000011920928955078125, 0.0);
    float step_ = 0.7599999904632568359375;
    float3 at = float3(0.0, 0.0, fast::min(high, 0.300000011920928955078125));
    for (int i = 0; i < 7; i++)
    {
        float len = fast::min(left, step_);
        float param = ((float(i) * step_) + (len * 0.5)) / 5.400000095367431640625;
        float param_1 = t;
        float2 a = lean_props_vert(param, param_1);
        at += (float3(sin(a.x), cos(a.x) * sin(a.y), cos(a.x) * cos(a.y)) * len);
        left -= len;
    }
    float param_2 = fast::max(high - 0.300000011920928955078125, 0.0) / 5.400000095367431640625;
    float param_3 = t;
    float2 a_1 = lean_props_vert(param_2, param_3);
    float3 up = float3(sin(a_1.x), cos(a_1.x) * sin(a_1.y), cos(a_1.x) * cos(a_1.y));
    float3 right = fast::normalize(float3(cos(a_1.x), 0.0, -sin(a_1.x)));
    float3 ahead = cross(up, right);
    float3 q = float3(p.xy, 0.0);
    float3 m = n;
    if (!body)
    {
        float side = sign(arm);
        float b = ((side * abs(arm)) * ((0.75 * sin((t * 6.099999904632568359375) + (side * 1.39999997615814208984375))) - (0.449999988079071044921875 * sin((t * 1.89999997615814208984375) + side)))) + (side * 0.119999997317790985107421875);
        float2 param_4 = float2(p.x, p.z - 3.75);
        float param_5 = b;
        q = float3(turned_props_vert(param_4, param_5), p.y).xzy;
        float2 param_6 = float2(n.x, n.z);
        float param_7 = b;
        m = float3(turned_props_vert(param_6, param_7), n.y).xzy;
    }
    p = ((at + (right * q.x)) + (ahead * q.y)) + (up * q.z);
    n = ((right * m.x) + (ahead * m.y)) + (up * m.z);
}

static inline __attribute__((always_inline))
void walk_props_vert(thread float3& p, thread float3& n, thread float3& i_more, thread float4& a_mark)
{
    float k = (-i_more.x) - 1.0;
    float stride = floor(k) / 31.0;
    float step_ = fract(k) * 6.283199787139892578125;
    float code = floor((a_mark.z * 255.0) + 0.5);
    float part = floor(code / 36.0);
    float w = (code - (part * 36.0)) / 35.0;
    float2 root = float2((a_mark.x * 3.0) - 1.5, a_mark.y * 2.0);
    if (part < 0.5)
    {
        return;
    }
    if (part < 1.5)
    {
        float low = fract(i_more.y);
        float look = (floor(i_more.y) / 31.5) - 1.0;
        float a = ((-1.7000000476837158203125) * low) * w;
        float b = (((-0.699999988079071044921875) * look) * w) * (1.0 - (0.4000000059604644775390625 * low));
        float2 param = p.yz - root;
        float param_1 = a;
        float2 _171 = (root + turned_props_vert(param, param_1)) + ((float2(0.100000001490116119384765625, -0.100000001490116119384765625) * low) * w);
        p.y = _171.x;
        p.z = _171.y;
        float2 param_2 = n.yz;
        float param_3 = a;
        float2 _181 = turned_props_vert(param_2, param_3);
        n.y = _181.x;
        n.z = _181.y;
        float2 param_4 = p.xy - float2(0.0, root.x);
        float param_5 = b;
        float2 _200 = turned_props_vert(param_4, param_5) + float2(0.0, root.x);
        p.x = _200.x;
        p.y = _200.y;
        float2 param_6 = n.xy;
        float param_7 = b;
        float2 _210 = turned_props_vert(param_6, param_7);
        n.x = _210.x;
        n.y = _210.y;
    }
    else
    {
        if (part < 2.5)
        {
            float2 param_8 = p.xz - float2(0.0, root.y);
            float param_9 = i_more.z * w;
            float2 _237 = turned_props_vert(param_8, param_9) + float2(0.0, root.y);
            p.x = _237.x;
            p.z = _237.y;
            float2 param_10 = n.xz;
            float param_11 = i_more.z * w;
            float2 _250 = turned_props_vert(param_10, param_11);
            n.x = _250.x;
            n.z = _250.y;
        }
        else
        {
            float _261;
            if (part < 3.5)
            {
                _261 = 1.57079994678497314453125;
            }
            else
            {
                float _269;
                if (part < 4.5)
                {
                    _269 = 4.712399959564208984375;
                }
                else
                {
                    _269 = (part < 5.5) ? 0.0 : 3.1415998935699462890625;
                }
                _261 = _269;
            }
            float turn = step_ + _261;
            float a_1 = ((0.37999999523162841796875 * stride) * sin(turn)) * w;
            float2 param_12 = p.yz - root;
            float param_13 = a_1;
            float2 _300 = root + turned_props_vert(param_12, param_13);
            p.y = _300.x;
            p.z = _300.y;
            p.z += ((((0.12999999523162841796875 * stride) * fast::max(cos(turn), 0.0)) * w) * w);
            float2 param_14 = n.yz;
            float param_15 = a_1;
            float2 _325 = turned_props_vert(param_14, param_15);
            n.y = _325.x;
            n.z = _325.y;
        }
    }
}

vertex props_vert_out props_vert(props_vert_in in [[stage_in]], constant Frame_props_vert& _410 [[buffer(13)]])
{
    props_vert_out out = {};
    float3 place = in.a_place;
    float3 normal = in.a_normal;
    out.v_mark = in.a_mark;
    out.v_more = in.i_more;
    if (in.i_more.x < (-50.0))
    {
        float3 param = place;
        float3 param_1 = normal;
        dance_props_vert(param, param_1, in.i_more, in.a_mark, _410);
        place = param;
        normal = param_1;
        out.v_more = float3(0.0);
    }
    else
    {
        if (in.i_more.x < 0.0)
        {
            float3 param_2 = place;
            float3 param_3 = normal;
            walk_props_vert(param_2, param_3, in.i_more, in.a_mark);
            place = param_2;
            normal = param_3;
            out.v_more = float3(0.0);
            out.v_mark = float4(0.0, 0.0500000007450580596923828125, 0.0, in.a_mark.w);
        }
    }
    float4 p = float4(place, 1.0);
    float3 at = float3(dot(in.i_x, p), dot(in.i_y, p), dot(in.i_z, p));
    float t = ((((_410.cam.w * 1.7000000476837158203125) + (in.i_x.w * 0.37000000476837158203125)) + (in.i_y.w * 0.23000000417232513427734375)) + (in.a_place.x * 0.60000002384185791015625)) + (in.a_place.y * 0.5);
    if (in.i_more.x >= 0.0)
    {
        at += (float3((0.100000001490116119384765625 * sin(t)) + (0.0500000007450580596923828125 * sin(t * 2.7000000476837158203125)), (0.07999999821186065673828125 * cos(t * 0.829999983310699462890625)) + (0.039999999105930328369140625 * sin(t * 3.099999904632568359375)), 0.0500000007450580596923828125 * sin(t * 1.2999999523162841796875)) * in.a_mark.z);
    }
    out.v_place = at;
    out.v_normal = fast::normalize(float3(dot(in.i_x.xyz, normal), dot(in.i_y.xyz, normal), dot(in.i_z.xyz, normal)));
    out.v_spot = in.a_spot;
    out.v_tint = in.i_tint;
    out.gl_Position = _410.eye * float4(at, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// props, what colour
struct Frame_props_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct props_frag_out
{
    float4 colour [[color(0)]];
};

struct props_frag_in
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
    float3 v_more [[user(locn5)]];
};

static inline __attribute__((always_inline))
float clear_view_props_frag(thread const float3& at, constant Frame_props_frag& _42)
{
    float3 up = fast::normalize(_42.cam.xyz - _42.hero.xyz);
    float3 d = at - _42.hero.xyz;
    float along = dot(d, up);
    float off = length(d - (up * along));
    return (fast::max(smoothstep(2.2000000476837158203125, 3.900000095367431640625, off), 1.0 - smoothstep(1.60000002384185791015625, 2.599999904632568359375, along)) * 0.87999999523162841796875) + 0.119999997317790985107421875;
}

static inline __attribute__((always_inline))
void thin_out_props_frag(thread const float& a)
{
}

static inline __attribute__((always_inline))
float lit_props_frag(thread const float3& at, thread const float3& n, constant Frame_props_frag& _42, depth2d<float> shade, sampler shadeSmplr)
{
    float3 p = ((_42.sun * float4(at + (n * 0.0900000035762786865234375), 1.0)).xyz * 0.5) + float3(0.5);
    p.y = 1.0 - p.y;
    float2 edge = fast::min(p.xy, float2(1.0) - p.xy);
    float inside = smoothstep(0.0, 0.0599999986588954925537109375, fast::min(edge.x, edge.y));
    bool _92 = inside <= 0.0;
    bool _100;
    if (!_92)
    {
        _100 = p.z > 1.0;
    }
    else
    {
        _100 = _92;
    }
    if (_100)
    {
        return 1.0;
    }
    float3 _120 = float3(p.xy + float2(-0.0006196289323270320892333984375, -0.00026367188547737896442413330078125), p.z);
    float3 _133 = float3(p.xy + float2(0.00026367188547737896442413330078125, -0.0006196289323270320892333984375), p.z);
    float3 _147 = float3(p.xy + float2(0.0006196289323270320892333984375, 0.00026367188547737896442413330078125), p.z);
    float3 _160 = float3(p.xy + float2(-0.00026367188547737896442413330078125, 0.0006196289323270320892333984375), p.z);
    float3 _171 = float3(p.xy, p.z);
    float s = (((shade.sample_compare(shadeSmplr, _120.xy, _120.z) + shade.sample_compare(shadeSmplr, _133.xy, _133.z)) + shade.sample_compare(shadeSmplr, _147.xy, _147.z)) + shade.sample_compare(shadeSmplr, _160.xy, _160.z)) + shade.sample_compare(shadeSmplr, _171.xy, _171.z);
    return mix(1.0, s * 0.20000000298023223876953125, inside * _42.sunward.w);
}

static inline __attribute__((always_inline))
float3 around_props_frag(thread const float3& n, constant Frame_props_frag& _42)
{
    return mix(_42.bounce.xyz, _42.skylight.xyz, float3((n.z * 0.5) + 0.5));
}

static inline __attribute__((always_inline))
float3 mirror_props_frag(thread const float3& r, thread const float& rough, constant Frame_props_frag& _42)
{
    float up = r.z;
    float3 high = mix(float3(0.800000011920928955078125, 0.89999997615814208984375, 1.0499999523162841796875), float3(0.23999999463558197021484375, 0.4199999868869781494140625, 0.7799999713897705078125), float3(smoothstep(0.100000001490116119384765625, 0.949999988079071044921875, up)));
    float cloud = smoothstep(0.3499999940395355224609375, 0.75, (sin(((r.x * 3.099999904632568359375) + (r.y * 1.7000000476837158203125)) + 0.60000002384185791015625) * 0.5) + 0.5) * smoothstep(0.1500000059604644775390625, 0.5, up);
    high = mix(high, float3(1.14999997615814208984375, 1.12000000476837158203125, 1.08000004291534423828125), float3(cloud * 0.550000011920928955078125));
    float3 low = mix(float3(0.100000001490116119384765625, 0.119999997317790985107421875, 0.0500000007450580596923828125), float3(0.3400000035762786865234375, 0.25, 0.1599999964237213134765625), float3(1.0 - smoothstep(-0.60000002384185791015625, -0.0500000007450580596923828125, up)));
    float edge = 0.02999999932944774627685546875 + (rough * 0.5);
    float3 c = mix(low, high, float3(smoothstep(0.100000001490116119384765625 - edge, 0.100000001490116119384765625 + edge, up)));
    float s = fast::max(dot(r, _42.sunward.xyz), 0.0);
    return c + (_42.sunlight.xyz * (powr(s, mix(900.0, 24.0, rough)) * mix(9.0, 0.5, rough)));
}

static inline __attribute__((always_inline))
float3 finish_props_frag(thread float3& c, thread const float3& at, constant Frame_props_frag& _42)
{
    c = mix(c, _42.haze.xyz * 0.62000000476837158203125, float3(0.4199999868869781494140625 * smoothstep(1.5, 11.0, _42.hero.z - at.z)));
    float off = smoothstep(_42.hero.w * 0.550000011920928955078125, _42.hero.w * 1.89999997615814208984375, length(at.xy - _42.hero.xy));
    float grey = dot(c, float3(0.2125999927520751953125, 0.715200006961822509765625, 0.072200000286102294921875));
    c = mix(c, float3(grey), float3(0.180000007152557373046875 * off)) * (1.0 - (0.300000011920928955078125 * off));
    c = mix(c, _42.haze.xyz, float3(_42.haze.w * smoothstep(42.0, 120.0, length(at - _42.cam.xyz))));
    c = (c * ((c * 2.5099999904632568359375) + float3(0.02999999932944774627685546875))) / ((c * ((c * 2.4300000667572021484375) + float3(0.589999973773956298828125))) + float3(0.14000000059604644775390625));
    return powr(fast::clamp(c, float3(0.0), float3(1.0)), float3(0.4545454680919647216796875));
}

fragment props_frag_out props_frag(props_frag_in in [[stage_in]], constant Frame_props_frag& _42 [[buffer(13)]], texture2d<float> props [[texture(5)]], depth2d<float> shade [[texture(12)]], sampler propsSmplr [[sampler(5)]], sampler shadeSmplr [[sampler(12)]])
{
    props_frag_out out = {};
    float3 param = in.v_place;
    float clear = clear_view_props_frag(param, _42);
    float param_1 = clear;
    thin_out_props_frag(param_1);
    float3 c = props.sample(propsSmplr, in.v_spot).xyz;
    c *= mix(float3(1.0), in.v_tint.xyz, float3(in.v_mark.x));
    float3 n = fast::normalize(in.v_normal);
    float3 param_2 = in.v_place;
    float3 param_3 = n;
    float s = lit_props_frag(param_2, param_3, _42, shade, shadeSmplr);
    float face = fast::max(dot(n, _42.sunward.xyz), 0.0);
    float3 v = fast::normalize(_42.cam.xyz - in.v_place);
    float3 param_4 = n;
    float3 o = c * ((_42.sunlight.xyz * (face * s)) + (around_props_frag(param_4, _42) * in.v_mark.w));
    float f = 0.039999999105930328369140625 + (0.60000002384185791015625 * powr(fast::clamp(1.0 - dot(v, n), 0.0, 1.0), 4.0));
    float3 param_5 = reflect(-v, n);
    float param_6 = 0.449999988079071044921875;
    o += (mirror_props_frag(param_5, param_6, _42) * (((in.v_mark.y * f) * mix(0.4000000059604644775390625, 1.0, s)) * in.v_mark.w));
    o += (c * in.v_more.y);
    float3 param_7 = o;
    float3 param_8 = in.v_place;
    float3 _575 = finish_props_frag(param_7, param_8, _42);
    out.colour = float4(_575, clear);
    return out;
}

// rock, where
struct Frame_rock_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct rock_vert_out
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
    float3 v_more [[user(locn5)]];
    float4 gl_Position [[position]];
};

struct rock_vert_in
{
    float3 a_place [[attribute(0)]];
    float3 a_normal [[attribute(1)]];
    float2 a_spot [[attribute(2)]];
    float4 a_mark [[attribute(3)]];
    float4 i_x [[attribute(4)]];
    float4 i_y [[attribute(5)]];
    float4 i_z [[attribute(6)]];
    float4 i_tint [[attribute(7)]];
    float3 i_more [[attribute(8)]];
};

vertex rock_vert_out rock_vert(rock_vert_in in [[stage_in]], constant Frame_rock_vert& _82 [[buffer(13)]])
{
    rock_vert_out out = {};
    float3 place = in.a_place;
    float3 normal = in.a_normal;
    out.v_mark = in.a_mark;
    out.v_more = in.i_more;
    float4 p = float4(place, 1.0);
    float3 at = float3(dot(in.i_x, p), dot(in.i_y, p), dot(in.i_z, p));
    out.v_place = at;
    out.v_normal = fast::normalize(float3(dot(in.i_x.xyz, normal), dot(in.i_y.xyz, normal), dot(in.i_z.xyz, normal)));
    out.v_spot = in.a_spot;
    out.v_tint = in.i_tint;
    out.gl_Position = _82.eye * float4(at, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// rock, what colour
struct Frame_rock_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct rock_frag_out
{
    float4 colour [[color(0)]];
};

struct rock_frag_in
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
};

static inline __attribute__((always_inline))
float lit_rock_frag(thread const float3& at, thread const float3& n, constant Frame_rock_frag& _28, depth2d<float> shade, sampler shadeSmplr)
{
    float3 p = ((_28.sun * float4(at + (n * 0.0900000035762786865234375), 1.0)).xyz * 0.5) + float3(0.5);
    p.y = 1.0 - p.y;
    float2 edge = fast::min(p.xy, float2(1.0) - p.xy);
    float inside = smoothstep(0.0, 0.0599999986588954925537109375, fast::min(edge.x, edge.y));
    bool _79 = inside <= 0.0;
    bool _87;
    if (!_79)
    {
        _87 = p.z > 1.0;
    }
    else
    {
        _87 = _79;
    }
    if (_87)
    {
        return 1.0;
    }
    float3 _107 = float3(p.xy + float2(-0.0006196289323270320892333984375, -0.00026367188547737896442413330078125), p.z);
    float3 _120 = float3(p.xy + float2(0.00026367188547737896442413330078125, -0.0006196289323270320892333984375), p.z);
    float3 _134 = float3(p.xy + float2(0.0006196289323270320892333984375, 0.00026367188547737896442413330078125), p.z);
    float3 _147 = float3(p.xy + float2(-0.00026367188547737896442413330078125, 0.0006196289323270320892333984375), p.z);
    float3 _158 = float3(p.xy, p.z);
    float s = (((shade.sample_compare(shadeSmplr, _107.xy, _107.z) + shade.sample_compare(shadeSmplr, _120.xy, _120.z)) + shade.sample_compare(shadeSmplr, _134.xy, _134.z)) + shade.sample_compare(shadeSmplr, _147.xy, _147.z)) + shade.sample_compare(shadeSmplr, _158.xy, _158.z);
    return mix(1.0, s * 0.20000000298023223876953125, inside * _28.sunward.w);
}

static inline __attribute__((always_inline))
float3 around_rock_frag(thread const float3& n, constant Frame_rock_frag& _28)
{
    return mix(_28.bounce.xyz, _28.skylight.xyz, float3((n.z * 0.5) + 0.5));
}

static inline __attribute__((always_inline))
float3 finish_rock_frag(thread float3& c, thread const float3& at, constant Frame_rock_frag& _28)
{
    c = mix(c, _28.haze.xyz * 0.62000000476837158203125, float3(0.4199999868869781494140625 * smoothstep(1.5, 11.0, _28.hero.z - at.z)));
    float off = smoothstep(_28.hero.w * 0.550000011920928955078125, _28.hero.w * 1.89999997615814208984375, length(at.xy - _28.hero.xy));
    float grey = dot(c, float3(0.2125999927520751953125, 0.715200006961822509765625, 0.072200000286102294921875));
    c = mix(c, float3(grey), float3(0.180000007152557373046875 * off)) * (1.0 - (0.300000011920928955078125 * off));
    c = mix(c, _28.haze.xyz, float3(_28.haze.w * smoothstep(42.0, 120.0, length(at - _28.cam.xyz))));
    c = (c * ((c * 2.5099999904632568359375) + float3(0.02999999932944774627685546875))) / ((c * ((c * 2.4300000667572021484375) + float3(0.589999973773956298828125))) + float3(0.14000000059604644775390625));
    return powr(fast::clamp(c, float3(0.0), float3(1.0)), float3(0.4545454680919647216796875));
}

fragment rock_frag_out rock_frag(rock_frag_in in [[stage_in]], constant Frame_rock_frag& _28 [[buffer(13)]], texture2d<float> grass [[texture(0)]], texture2d<float> rock [[texture(4)]], depth2d<float> shade [[texture(12)]], sampler grassSmplr [[sampler(0)]], sampler rockSmplr [[sampler(4)]], sampler shadeSmplr [[sampler(12)]])
{
    rock_frag_out out = {};
    float4 k = rock.sample(rockSmplr, (in.v_spot * 8.0));
    float big = rock.sample(rockSmplr, ((in.v_spot * 1.7000000476837158203125) + float2(0.300000011920928955078125))).y;
    float4 g = grass.sample(grassSmplr, (in.v_place.xy / float2(12.0)));
    float3 n = fast::normalize(in.v_normal);
    float3 c = (k.xyz * in.v_tint.xyz) * (0.550000011920928955078125 + (0.89999997615814208984375 * big));
    c = mix(c, g.xyz * 0.920000016689300537109375, float3(smoothstep(0.3499999940395355224609375, 0.64999997615814208984375, (in.v_mark.z * 1.25) + ((g.w - k.w) * 0.449999988079071044921875))));
    float3 param = in.v_place;
    float3 param_1 = n;
    float s = lit_rock_frag(param, param_1, _28, shade, shadeSmplr);
    float face = fast::max(dot(n, _28.sunward.xyz), 0.0);
    float3 param_2 = n;
    float3 o = c * ((_28.sunlight.xyz * (face * s)) + (around_rock_frag(param_2, _28) * in.v_mark.w));
    float3 param_3 = o;
    float3 param_4 = in.v_place;
    float3 _408 = finish_rock_frag(param_3, param_4, _28);
    out.colour = float4(_408, 1.0);
    return out;
}

// car, where
struct Frame_car_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct car_vert_out
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
    float3 v_more [[user(locn5)]];
    float4 gl_Position [[position]];
};

struct car_vert_in
{
    float3 a_place [[attribute(0)]];
    float3 a_normal [[attribute(1)]];
    float2 a_spot [[attribute(2)]];
    float4 a_mark [[attribute(3)]];
    float4 i_x [[attribute(4)]];
    float4 i_y [[attribute(5)]];
    float4 i_z [[attribute(6)]];
    float4 i_tint [[attribute(7)]];
    float3 i_more [[attribute(8)]];
};

vertex car_vert_out car_vert(car_vert_in in [[stage_in]], constant Frame_car_vert& _82 [[buffer(13)]])
{
    car_vert_out out = {};
    float3 place = in.a_place;
    float3 normal = in.a_normal;
    out.v_mark = in.a_mark;
    out.v_more = in.i_more;
    float4 p = float4(place, 1.0);
    float3 at = float3(dot(in.i_x, p), dot(in.i_y, p), dot(in.i_z, p));
    out.v_place = at;
    out.v_normal = fast::normalize(float3(dot(in.i_x.xyz, normal), dot(in.i_y.xyz, normal), dot(in.i_z.xyz, normal)));
    out.v_spot = in.a_spot;
    out.v_tint = in.i_tint;
    out.gl_Position = _82.eye * float4(at, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// car, what colour
// Implementation of the GLSL mod_car_frag() function, which is slightly different than Metal fmod()
template<typename Tx, typename Ty>
inline Tx mod_car_frag(Tx x, Ty y)
{
    return x - y * floor(x / y);
}

struct Frame_car_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct car_frag_out
{
    float4 colour [[color(0)]];
};

struct car_frag_in
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
    float3 v_more [[user(locn5)]];
};

static inline __attribute__((always_inline))
float lit_car_frag(thread const float3& at, thread const float3& n, constant Frame_car_frag& _34, depth2d<float> shade, sampler shadeSmplr)
{
    float3 p = ((_34.sun * float4(at + (n * 0.0900000035762786865234375), 1.0)).xyz * 0.5) + float3(0.5);
    p.y = 1.0 - p.y;
    float2 edge = fast::min(p.xy, float2(1.0) - p.xy);
    float inside = smoothstep(0.0, 0.0599999986588954925537109375, fast::min(edge.x, edge.y));
    bool _84 = inside <= 0.0;
    bool _92;
    if (!_84)
    {
        _92 = p.z > 1.0;
    }
    else
    {
        _92 = _84;
    }
    if (_92)
    {
        return 1.0;
    }
    float3 _112 = float3(p.xy + float2(-0.0006196289323270320892333984375, -0.00026367188547737896442413330078125), p.z);
    float3 _125 = float3(p.xy + float2(0.00026367188547737896442413330078125, -0.0006196289323270320892333984375), p.z);
    float3 _139 = float3(p.xy + float2(0.0006196289323270320892333984375, 0.00026367188547737896442413330078125), p.z);
    float3 _152 = float3(p.xy + float2(-0.00026367188547737896442413330078125, 0.0006196289323270320892333984375), p.z);
    float3 _163 = float3(p.xy, p.z);
    float s = (((shade.sample_compare(shadeSmplr, _112.xy, _112.z) + shade.sample_compare(shadeSmplr, _125.xy, _125.z)) + shade.sample_compare(shadeSmplr, _139.xy, _139.z)) + shade.sample_compare(shadeSmplr, _152.xy, _152.z)) + shade.sample_compare(shadeSmplr, _163.xy, _163.z);
    return mix(1.0, s * 0.20000000298023223876953125, inside * _34.sunward.w);
}

static inline __attribute__((always_inline))
float3 around_car_frag(thread const float3& n, constant Frame_car_frag& _34)
{
    return mix(_34.bounce.xyz, _34.skylight.xyz, float3((n.z * 0.5) + 0.5));
}

static inline __attribute__((always_inline))
float3 mirror_car_frag(thread const float3& r, thread const float& rough, constant Frame_car_frag& _34)
{
    float up = r.z;
    float3 high = mix(float3(0.800000011920928955078125, 0.89999997615814208984375, 1.0499999523162841796875), float3(0.23999999463558197021484375, 0.4199999868869781494140625, 0.7799999713897705078125), float3(smoothstep(0.100000001490116119384765625, 0.949999988079071044921875, up)));
    float cloud = smoothstep(0.3499999940395355224609375, 0.75, (sin(((r.x * 3.099999904632568359375) + (r.y * 1.7000000476837158203125)) + 0.60000002384185791015625) * 0.5) + 0.5) * smoothstep(0.1500000059604644775390625, 0.5, up);
    high = mix(high, float3(1.14999997615814208984375, 1.12000000476837158203125, 1.08000004291534423828125), float3(cloud * 0.550000011920928955078125));
    float3 low = mix(float3(0.100000001490116119384765625, 0.119999997317790985107421875, 0.0500000007450580596923828125), float3(0.3400000035762786865234375, 0.25, 0.1599999964237213134765625), float3(1.0 - smoothstep(-0.60000002384185791015625, -0.0500000007450580596923828125, up)));
    float edge = 0.02999999932944774627685546875 + (rough * 0.5);
    float3 c = mix(low, high, float3(smoothstep(0.100000001490116119384765625 - edge, 0.100000001490116119384765625 + edge, up)));
    float s = fast::max(dot(r, _34.sunward.xyz), 0.0);
    return c + (_34.sunlight.xyz * (powr(s, mix(900.0, 24.0, rough)) * mix(9.0, 0.5, rough)));
}

static inline __attribute__((always_inline))
float3 finish_car_frag(thread float3& c, thread const float3& at, constant Frame_car_frag& _34)
{
    c = mix(c, _34.haze.xyz * 0.62000000476837158203125, float3(0.4199999868869781494140625 * smoothstep(1.5, 11.0, _34.hero.z - at.z)));
    float off = smoothstep(_34.hero.w * 0.550000011920928955078125, _34.hero.w * 1.89999997615814208984375, length(at.xy - _34.hero.xy));
    float grey = dot(c, float3(0.2125999927520751953125, 0.715200006961822509765625, 0.072200000286102294921875));
    c = mix(c, float3(grey), float3(0.180000007152557373046875 * off)) * (1.0 - (0.300000011920928955078125 * off));
    c = mix(c, _34.haze.xyz, float3(_34.haze.w * smoothstep(42.0, 120.0, length(at - _34.cam.xyz))));
    c = (c * ((c * 2.5099999904632568359375) + float3(0.02999999932944774627685546875))) / ((c * ((c * 2.4300000667572021484375) + float3(0.589999973773956298828125))) + float3(0.14000000059604644775390625));
    return powr(fast::clamp(c, float3(0.0), float3(1.0)), float3(0.4545454680919647216796875));
}

fragment car_frag_out car_frag(car_frag_in in [[stage_in]], constant Frame_car_frag& _34 [[buffer(13)]], texture2d<float> cars [[texture(6)]], depth2d<float> shade [[texture(12)]], sampler carsSmplr [[sampler(6)]], sampler shadeSmplr [[sampler(12)]])
{
    car_frag_out out = {};
    float who = floor(in.v_more.x + 0.5);
    float4 p = cars.sample(carsSmplr, ((in.v_spot + float2(mod_car_frag(who, 2.0), floor(who * 0.5))) * 0.5));
    float3 n = fast::normalize(in.v_normal);
    float3 v = fast::normalize(_34.cam.xyz - in.v_place);
    float hurt = in.v_more.y;
    float soot = hurt * smoothstep(0.25, 0.75, (fract(sin(dot(floor(in.v_spot * 48.0), float2(12.979999542236328125, 78.23000335693359375))) * 43758.5) * 0.5) + (0.5 * hurt));
    float3 c = mix(p.xyz, float3(0.02999999932944774627685546875, 0.026000000536441802978515625, 0.0240000002086162567138671875), float3(soot * 0.800000011920928955078125)) * in.v_tint.xyz;
    float gloss = (in.v_mark.y * p.w) * (1.0 - (soot * 0.89999997615814208984375));
    float3 param = in.v_place;
    float3 param_1 = n;
    float s = lit_car_frag(param, param_1, _34, shade, shadeSmplr);
    float face = fast::max(dot(n, _34.sunward.xyz), 0.0);
    float3 param_2 = n;
    float3 o = c * ((_34.sunlight.xyz * (face * s)) + (around_car_frag(param_2, _34) * in.v_mark.w));
    float dark = 1.0 - smoothstep(0.0199999995529651641845703125, 0.100000001490116119384765625, dot(c, float3(0.333000004291534423828125)));
    float f = mix(0.0500000007450580596923828125, 0.12999999523162841796875, dark * step(0.89999997615814208984375, p.w)) + (0.75 * powr(fast::clamp(1.0 - dot(v, n), 0.0, 1.0), 4.0));
    float3 param_3 = reflect(-v, n);
    float param_4 = 0.0199999995529651641845703125 + (0.5 * (1.0 - p.w));
    o += (mirror_car_frag(param_3, param_4, _34) * (((gloss * f) * mix(0.449999988079071044921875, 1.0, s)) * mix(0.3499999940395355224609375, 1.0, in.v_mark.w)));
    float lamp = ((step(0.3499999940395355224609375, c.x) * step(c.y, 0.0599999986588954925537109375)) * step(0.7200000286102294921875, in.v_spot.y)) * step(in.v_spot.x, 0.4099999964237213134765625);
    o += ((float3(3.2000000476837158203125, 0.25, 0.119999997317790985107421875) * lamp) * in.v_more.z);
    float3 param_5 = o;
    float3 param_6 = in.v_place;
    float3 _609 = finish_car_frag(param_5, param_6, _34);
    out.colour = float4(_609, 1.0);
    return out;
}

// leaf, where
struct Frame_leaf_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct leaf_vert_out
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
    float3 v_more [[user(locn5)]];
    float4 gl_Position [[position]];
};

struct leaf_vert_in
{
    float3 a_place [[attribute(0)]];
    float3 a_normal [[attribute(1)]];
    float2 a_spot [[attribute(2)]];
    float4 a_mark [[attribute(3)]];
    float4 i_x [[attribute(4)]];
    float4 i_y [[attribute(5)]];
    float4 i_z [[attribute(6)]];
    float4 i_tint [[attribute(7)]];
    float3 i_more [[attribute(8)]];
};

vertex leaf_vert_out leaf_vert(leaf_vert_in in [[stage_in]], constant Frame_leaf_vert& _53 [[buffer(13)]])
{
    leaf_vert_out out = {};
    float3 place = in.a_place;
    float3 normal = in.a_normal;
    out.v_mark = in.a_mark;
    out.v_more = in.i_more;
    float4 p = float4(place, 1.0);
    float3 at = float3(dot(in.i_x, p), dot(in.i_y, p), dot(in.i_z, p));
    float t = ((((_53.cam.w * 1.7000000476837158203125) + (in.i_x.w * 0.37000000476837158203125)) + (in.i_y.w * 0.23000000417232513427734375)) + (in.a_place.x * 0.60000002384185791015625)) + (in.a_place.y * 0.5);
    if (in.i_more.x >= 0.0)
    {
        at += (float3((0.100000001490116119384765625 * sin(t)) + (0.0500000007450580596923828125 * sin(t * 2.7000000476837158203125)), (0.07999999821186065673828125 * cos(t * 0.829999983310699462890625)) + (0.039999999105930328369140625 * sin(t * 3.099999904632568359375)), 0.0500000007450580596923828125 * sin(t * 1.2999999523162841796875)) * in.a_mark.z);
    }
    out.v_place = at;
    out.v_normal = fast::normalize(float3(dot(in.i_x.xyz, normal), dot(in.i_y.xyz, normal), dot(in.i_z.xyz, normal)));
    out.v_spot = in.a_spot;
    out.v_tint = in.i_tint;
    out.gl_Position = _53.eye * float4(at, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// leaf, what colour
struct Frame_leaf_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct leaf_frag_out
{
    float4 colour [[color(0)]];
};

struct leaf_frag_in
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 v_tint [[user(locn4)]];
};

static inline __attribute__((always_inline))
float clear_view_leaf_frag(thread const float3& at, constant Frame_leaf_frag& _37)
{
    float3 up = fast::normalize(_37.cam.xyz - _37.hero.xyz);
    float3 d = at - _37.hero.xyz;
    float along = dot(d, up);
    float off = length(d - (up * along));
    return (fast::max(smoothstep(2.2000000476837158203125, 3.900000095367431640625, off), 1.0 - smoothstep(1.60000002384185791015625, 2.599999904632568359375, along)) * 0.87999999523162841796875) + 0.119999997317790985107421875;
}

static inline __attribute__((always_inline))
void thin_out_leaf_frag(thread const float& a)
{
}

static inline __attribute__((always_inline))
float lit_leaf_frag(thread const float3& at, thread const float3& n, constant Frame_leaf_frag& _37, depth2d<float> shade, sampler shadeSmplr)
{
    float3 p = ((_37.sun * float4(at + (n * 0.0900000035762786865234375), 1.0)).xyz * 0.5) + float3(0.5);
    p.y = 1.0 - p.y;
    float2 edge = fast::min(p.xy, float2(1.0) - p.xy);
    float inside = smoothstep(0.0, 0.0599999986588954925537109375, fast::min(edge.x, edge.y));
    bool _87 = inside <= 0.0;
    bool _95;
    if (!_87)
    {
        _95 = p.z > 1.0;
    }
    else
    {
        _95 = _87;
    }
    if (_95)
    {
        return 1.0;
    }
    float3 _115 = float3(p.xy + float2(-0.0006196289323270320892333984375, -0.00026367188547737896442413330078125), p.z);
    float3 _128 = float3(p.xy + float2(0.00026367188547737896442413330078125, -0.0006196289323270320892333984375), p.z);
    float3 _142 = float3(p.xy + float2(0.0006196289323270320892333984375, 0.00026367188547737896442413330078125), p.z);
    float3 _155 = float3(p.xy + float2(-0.00026367188547737896442413330078125, 0.0006196289323270320892333984375), p.z);
    float3 _166 = float3(p.xy, p.z);
    float s = (((shade.sample_compare(shadeSmplr, _115.xy, _115.z) + shade.sample_compare(shadeSmplr, _128.xy, _128.z)) + shade.sample_compare(shadeSmplr, _142.xy, _142.z)) + shade.sample_compare(shadeSmplr, _155.xy, _155.z)) + shade.sample_compare(shadeSmplr, _166.xy, _166.z);
    return mix(1.0, s * 0.20000000298023223876953125, inside * _37.sunward.w);
}

static inline __attribute__((always_inline))
float3 around_leaf_frag(thread const float3& n, constant Frame_leaf_frag& _37)
{
    return mix(_37.bounce.xyz, _37.skylight.xyz, float3((n.z * 0.5) + 0.5));
}

static inline __attribute__((always_inline))
float3 finish_leaf_frag(thread float3& c, thread const float3& at, constant Frame_leaf_frag& _37)
{
    c = mix(c, _37.haze.xyz * 0.62000000476837158203125, float3(0.4199999868869781494140625 * smoothstep(1.5, 11.0, _37.hero.z - at.z)));
    float off = smoothstep(_37.hero.w * 0.550000011920928955078125, _37.hero.w * 1.89999997615814208984375, length(at.xy - _37.hero.xy));
    float grey = dot(c, float3(0.2125999927520751953125, 0.715200006961822509765625, 0.072200000286102294921875));
    c = mix(c, float3(grey), float3(0.180000007152557373046875 * off)) * (1.0 - (0.300000011920928955078125 * off));
    c = mix(c, _37.haze.xyz, float3(_37.haze.w * smoothstep(42.0, 120.0, length(at - _37.cam.xyz))));
    c = (c * ((c * 2.5099999904632568359375) + float3(0.02999999932944774627685546875))) / ((c * ((c * 2.4300000667572021484375) + float3(0.589999973773956298828125))) + float3(0.14000000059604644775390625));
    return powr(fast::clamp(c, float3(0.0), float3(1.0)), float3(0.4545454680919647216796875));
}

fragment leaf_frag_out leaf_frag(leaf_frag_in in [[stage_in]], constant Frame_leaf_frag& _37 [[buffer(13)]], texture2d<float> leaves [[texture(7)]], depth2d<float> shade [[texture(12)]], sampler leavesSmplr [[sampler(7)]], sampler shadeSmplr [[sampler(12)]])
{
    leaf_frag_out out = {};
    float4 t = leaves.sample(leavesSmplr, in.v_spot);
    float2 dx = dfdx(in.v_spot) * float2(2048.0, 1536.0);
    float2 dy = dfdy(in.v_spot) * float2(2048.0, 1536.0);
    t.w *= (1.0 + (0.1599999964237213134765625 * log2(fast::max(fast::max(dot(dx, dx), dot(dy, dy)), 1.0))));
    float inside = fast::clamp(((t.w - 0.4199999868869781494140625) / fast::max(fwidth(t.w), 9.9999997473787516355514526367188e-05)) + 0.5, 0.0, 1.0);
    float3 param = in.v_place;
    float clear = clear_view_leaf_frag(param, _37);
    float a = inside * clear;
    if (a < 0.07999999821186065673828125)
    {
        discard_fragment();
    }
    float param_1 = step(0.5, inside) * clear;
    thin_out_leaf_frag(param_1);
    float3 c = (t.xyz * in.v_tint.xyz) * mix(float3(0.800000011920928955078125, 0.86000001430511474609375, 0.819999992847442626953125), float3(1.2000000476837158203125, 1.12000000476837158203125, 0.920000016689300537109375), float3(in.v_mark.y));
    float3 n = fast::normalize(in.v_normal);
    float3 param_2 = in.v_place;
    float3 param_3 = float3(0.0, 0.0, 1.0);
    float s = lit_leaf_frag(param_2, param_3, _37, shade, shadeSmplr);
    float face = fast::clamp((dot(n, _37.sunward.xyz) * 0.7200000286102294921875) + 0.2800000011920928955078125, 0.0, 1.0);
    float3 v = fast::normalize(_37.cam.xyz - in.v_place);
    float through = powr(fast::clamp((dot(-v, _37.sunward.xyz) * 0.5) + 0.5, 0.0, 1.0), 2.0);
    float3 param_4 = n;
    float3 o = c * ((_37.sunlight.xyz * ((face * mix(0.180000007152557373046875, 1.0, s)) * in.v_mark.w)) + ((around_leaf_frag(param_4, _37) * in.v_mark.w) * 1.0499999523162841796875));
    o += (((c * float3(0.75, 0.949999988079071044921875, 0.25)) * _37.sunlight.xyz) * (((0.2199999988079071044921875 * through) * s) * in.v_mark.w));
    float3 param_5 = o;
    float3 param_6 = in.v_place;
    float3 _533 = finish_leaf_frag(param_5, param_6, _37);
    out.colour = float4(_533, a);
    return out;
}

// water, where
struct Frame_water_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct water_vert_out
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
    float4 gl_Position [[position]];
};

struct water_vert_in
{
    float3 a_place [[attribute(0)]];
    float3 a_normal [[attribute(1)]];
    float2 a_spot [[attribute(2)]];
    float4 a_mark [[attribute(3)]];
};

vertex water_vert_out water_vert(water_vert_in in [[stage_in]], constant Frame_water_vert& _36 [[buffer(13)]])
{
    water_vert_out out = {};
    out.v_place = in.a_place;
    out.v_normal = in.a_normal;
    out.v_spot = in.a_spot;
    out.v_mark = in.a_mark;
    out.gl_Position = _36.eye * float4(in.a_place, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// water, what colour
struct Frame_water_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct water_frag_out
{
    float4 colour [[color(0)]];
};

struct water_frag_in
{
    float3 v_place [[user(locn0)]];
    float3 v_normal [[user(locn1)]];
    float2 v_spot [[user(locn2)]];
    float4 v_mark [[user(locn3)]];
};

static inline __attribute__((always_inline))
float lit_water_frag(thread const float3& at, thread const float3& n, constant Frame_water_frag& _24, depth2d<float> shade, sampler shadeSmplr)
{
    float3 p = ((_24.sun * float4(at + (n * 0.0900000035762786865234375), 1.0)).xyz * 0.5) + float3(0.5);
    p.y = 1.0 - p.y;
    float2 edge = fast::min(p.xy, float2(1.0) - p.xy);
    float inside = smoothstep(0.0, 0.0599999986588954925537109375, fast::min(edge.x, edge.y));
    bool _75 = inside <= 0.0;
    bool _83;
    if (!_75)
    {
        _83 = p.z > 1.0;
    }
    else
    {
        _83 = _75;
    }
    if (_83)
    {
        return 1.0;
    }
    float3 _103 = float3(p.xy + float2(-0.0006196289323270320892333984375, -0.00026367188547737896442413330078125), p.z);
    float3 _116 = float3(p.xy + float2(0.00026367188547737896442413330078125, -0.0006196289323270320892333984375), p.z);
    float3 _130 = float3(p.xy + float2(0.0006196289323270320892333984375, 0.00026367188547737896442413330078125), p.z);
    float3 _143 = float3(p.xy + float2(-0.00026367188547737896442413330078125, 0.0006196289323270320892333984375), p.z);
    float3 _154 = float3(p.xy, p.z);
    float s = (((shade.sample_compare(shadeSmplr, _103.xy, _103.z) + shade.sample_compare(shadeSmplr, _116.xy, _116.z)) + shade.sample_compare(shadeSmplr, _130.xy, _130.z)) + shade.sample_compare(shadeSmplr, _143.xy, _143.z)) + shade.sample_compare(shadeSmplr, _154.xy, _154.z);
    return mix(1.0, s * 0.20000000298023223876953125, inside * _24.sunward.w);
}

static inline __attribute__((always_inline))
float3 finish_water_frag(thread float3& c, thread const float3& at, constant Frame_water_frag& _24)
{
    c = mix(c, _24.haze.xyz * 0.62000000476837158203125, float3(0.4199999868869781494140625 * smoothstep(1.5, 11.0, _24.hero.z - at.z)));
    float off = smoothstep(_24.hero.w * 0.550000011920928955078125, _24.hero.w * 1.89999997615814208984375, length(at.xy - _24.hero.xy));
    float grey = dot(c, float3(0.2125999927520751953125, 0.715200006961822509765625, 0.072200000286102294921875));
    c = mix(c, float3(grey), float3(0.180000007152557373046875 * off)) * (1.0 - (0.300000011920928955078125 * off));
    c = mix(c, _24.haze.xyz, float3(_24.haze.w * smoothstep(42.0, 120.0, length(at - _24.cam.xyz))));
    c = (c * ((c * 2.5099999904632568359375) + float3(0.02999999932944774627685546875))) / ((c * ((c * 2.4300000667572021484375) + float3(0.589999973773956298828125))) + float3(0.14000000059604644775390625));
    return powr(fast::clamp(c, float3(0.0), float3(1.0)), float3(0.4545454680919647216796875));
}

fragment water_frag_out water_frag(water_frag_in in [[stage_in]], constant Frame_water_frag& _24 [[buffer(13)]], texture2d<float> waves [[texture(10)]], depth2d<float> shade [[texture(12)]], sampler wavesSmplr [[sampler(10)]], sampler shadeSmplr [[sampler(12)]])
{
    water_frag_out out = {};
    float t = _24.cam.w;
    float runs = in.v_mark.w;
    float deep = (in.v_mark.x * 4.0) - 1.0;
    float field = smoothstep(0.3499999940395355224609375, 0.5, in.v_mark.z) * (1.0 - runs);
    float uneven = waves.sample(wavesSmplr, (in.v_place.xy / float2(9.69999980926513671875))).w + (0.3499999940395355224609375 * (waves.sample(wavesSmplr, ((in.v_place.xy / float2(2.900000095367431640625)) + float2(0.60000002384185791015625))).w - 0.5));
    deep -= ((((0.02999999932944774627685546875 + (0.14000000059604644775390625 * uneven)) + (0.017999999225139617919921875 * sin((t * 0.89999997615814208984375) + (uneven * 12.0)))) * (1.0 - smoothstep(0.0, 0.23999999463558197021484375, deep))) * (1.0 - field));
    float over = in.v_mark.z * runs;
    float2 w = in.v_place.xy;
    float2 way = fast::normalize(in.v_normal.xy + float2(0.0, 9.9999997473787516355514526367188e-05));
    float2 _372;
    if (runs > 0.5)
    {
        _372 = float2((in.v_spot.x - 0.5) * 32.0, in.v_spot.y * 1024.0);
    }
    else
    {
        _372 = w;
    }
    float2 p = _372;
    float quick = mix(0.119999997317790985107421875, mix(2.5, 0.5, smoothstep(2.5, 9.0, abs(p.x))), runs);
    float beat = t / 2.7999999523162841796875;
    float2 part = fract(float2(beat, beat + 0.5));
    float2 fresh = floor(float2(beat, beat + 0.5)) * 0.37000000476837158203125;
    float turn = abs((part.x * 2.0) - 1.0);
    float2 one = p - float2(0.0, (quick * 2.7999999523162841796875) * (part.x - 0.5));
    float2 two = p - float2(0.0, (quick * 2.7999999523162841796875) * (part.y - 0.5));
    float4 a = mix(waves.sample(wavesSmplr, ((one * float2(0.115000002086162567138671875, 0.08200000226497650146484375)) + float2(fresh.x))), waves.sample(wavesSmplr, (((two * float2(0.115000002086162567138671875, 0.08200000226497650146484375)) + float2(fresh.y)) + float2(0.5))), float4(turn));
    float4 b = mix(waves.sample(wavesSmplr, ((one.yx * 0.2700000107288360595703125) + float2(fresh.x))), waves.sample(wavesSmplr, (((two.yx * 0.2700000107288360595703125) + float2(fresh.y)) + float2(0.5))), float4(turn));
    float4 c = waves.sample(wavesSmplr, ((p * 0.550000011920928955078125) + (float2(0.0500000007450580596923828125, (-0.75) * mix(0.1500000059604644775390625, 1.0, runs)) * t)));
    float gust = waves.sample(wavesSmplr, (((p - ((float2(0.4000000059604644775390625, 1.2999999523162841796875) * runs) * t)) / float2(43.0)) + float2(0.12999999523162841796875))).w;
    float ruffled = ((smoothstep(0.300000011920928955078125, 0.660000026226043701171875, gust) * 0.800000011920928955078125) + 0.4000000059604644775390625) + (0.3499999940395355224609375 * in.v_mark.y);
    float2 s = ((((((a.xy - float2(0.5)) * 1.14999997615814208984375) + ((b.yx - float2(0.5)) * 0.75)) + ((c.xy - float2(0.5)) * 0.4000000059604644775390625)) * ruffled) * mix(0.550000011920928955078125, 1.0, runs)) * smoothstep(-0.0199999995529651641845703125, 0.3499999940395355224609375, deep);
    float2 _574;
    if (runs > 0.5)
    {
        _574 = (float2(way.y, -way.x) * s.x) + (way * s.y);
    }
    else
    {
        _574 = s;
    }
    float2 slope = _574;
    float3 v = fast::normalize(_24.cam.xyz - in.v_place);
    float3 n = fast::normalize(float3(-slope, 1.0));
    float3 param = in.v_place;
    float3 param_1 = float3(0.0, 0.0, 1.0);
    float sunny = lit_water_frag(param, param_1, _24, shade, shadeSmplr);
    float thick = 1.0 - exp((-fast::max(deep, 0.0)) * (mix(0.800000011920928955078125, 2.599999904632568359375, field) + (2.599999904632568359375 * over)));
    float3 body = mix(float3(0.070000000298023223876953125, 0.2700000107288360595703125, 0.2150000035762786865234375), float3(0.008000000379979610443115234375, 0.09600000083446502685546875, 0.1180000007152557373046875), float3(smoothstep(0.1500000059604644775390625, 1.60000002384185791015625, deep)));
    body = mix(body, float3(0.115000002086162567138671875, 0.104999996721744537353515625, 0.0599999986588954925537109375), float3(field * 0.75));
    body *= (1.0 + (1.5 * dot(slope, _24.sunward.xy)));
    float3 lamp = (_24.sunlight.xyz * (0.62000000476837158203125 * sunny)) + _24.skylight.xyz;
    float f = 0.054999999701976776123046875 + (0.5 * powr(fast::clamp(1.0 - dot(v, n), 0.0, 1.0), 2.2000000476837158203125));
    float cloud = smoothstep(0.4199999868869781494140625, 0.7400000095367431640625, waves.sample(wavesSmplr, (((w - (slope * 9.0)) / float2(58.0)) + (float2(0.0040000001899898052215576171875, 0.0024999999441206455230712890625) * t))).w);
    float3 sky = mix(float3(0.23999999463558197021484375, 0.449999988079071044921875, 0.7799999713897705078125), float3(1.0, 1.0299999713897705078125, 1.059999942779541015625), float3(cloud)) * mix(0.699999988079071044921875, 1.0, sunny);
    float3 steep = fast::normalize(float3((-slope) * 1.89999997615814208984375, 1.0));
    float lean = fast::max(dot(steep, fast::normalize(v + _24.sunward.xyz)), 0.0);
    float glint = (((1.10000002384185791015625 * powr(lean, 260.0)) * smoothstep(0.449999988079071044921875, 0.800000011920928955078125, c.w)) + (0.0599999986588954925537109375 * powr(lean, 30.0))) * sunny;
    float net = mix(waves.sample(wavesSmplr, (((one * float2(0.25, 0.189999997615814208984375)) + float2(fresh.x)) + float2(0.20000000298023223876953125))).z, waves.sample(wavesSmplr, (((two * float2(0.25, 0.189999997615814208984375)) + float2(fresh.y)) + float2(0.699999988079071044921875))).z, turn);
    float lap = (deep + (0.0500000007450580596923828125 * sin(((t * 1.5) + (p.y * 0.550000011920928955078125)) + (a.w * 5.0)))) + ((b.w - 0.5) * 0.20000000298023223876953125);
    float foam = (((1.0 - smoothstep(0.00999999977648258209228515625, 0.10999999940395355224609375, lap)) * smoothstep(-0.100000001490116119384765625, 0.0, deep)) * ((0.25 - (0.20999999344348907470703125 * in.v_mark.z)) + (0.550000011920928955078125 * net))) * mix(0.3499999940395355224609375, 1.0, runs);
    float drawn = waves.sample(wavesSmplr, float2((p.x * 0.310000002384185791015625) + (0.0199999995529651641845703125 * sin(p.y * 0.4000000059604644775390625)), (p.y - (3.400000095367431640625 * t)) * 0.07500000298023223876953125)).z;
    float torn = ((net * 0.550000011920928955078125) + (drawn * 0.60000002384185791015625)) + ((a.w - 0.5) * 0.5);
    foam = fast::max(foam, (0.949999988079071044921875 * smoothstep(1.019999980926513671875, 1.41999995708465576171875, torn + (in.v_mark.y * 0.949999988079071044921875))) * smoothstep(0.0, 0.07999999821186065673828125, deep));
    float thread0 = waves.sample(wavesSmplr, float2((p.x * 0.07500000298023223876953125) + (0.12999999523162841796875 * a.w), (p.y - (1.89999997615814208984375 * t)) * 0.02099999971687793731689453125)).z;
    foam = fast::max(foam, (((0.3400000035762786865234375 * runs) * smoothstep(0.300000011920928955078125, 0.89999997615814208984375, thread0)) * smoothstep(0.5, 0.7200000286102294921875, gust)) * smoothstep(0.20000000298023223876953125, 0.699999988079071044921875, deep));
    foam *= mix(1.0, 0.25, field);
    float alpha = 1.0 - ((1.0 - thick) * (1.0 - f));
    float3 rgb = ((((body * lamp) * thick) * (1.0 - f)) + (sky * f)) + (_24.sunlight.xyz * glint);
    float2 r1 = waves.sample(wavesSmplr, float2((p.x * 0.4000000059604644775390625) + (0.02999999932944774627685546875 * sin(p.y * 0.699999988079071044921875)), (p.y - (3.2000000476837158203125 * t)) * 0.115000002086162567138671875)).xy - float2(0.5);
    float2 r2 = waves.sample(wavesSmplr, float2((p.x * 0.23000000417232513427734375) + 0.4000000059604644775390625, (p.y - (2.2999999523162841796875 * t)) * 0.070000000298023223876953125)).xy - float2(0.5);
    float ripple = (((r1.x + (r1.y * 0.4000000059604644775390625)) + (r2.x * 0.800000011920928955078125)) * over) * smoothstep(0.0, 0.119999997317790985107421875, deep);
    alpha += ((1.0 - alpha) * fast::clamp((-ripple) * 0.449999988079071044921875, 0.0, 0.4000000059604644775390625));
    rgb += ((lamp * fast::max(ripple, 0.0)) * 0.62000000476837158203125);
    alpha = fast::max(alpha, fast::clamp(ripple * 0.62000000476837158203125, 0.0, 0.60000002384185791015625));
    rgb = mix(rgb, float3(0.819999992847442626953125, 0.86000001430511474609375, 0.839999973773956298828125) * (((_24.sunlight.xyz * sunny) * 0.75) + _24.skylight.xyz), float3(foam));
    alpha = mix(alpha, 1.0, foam);
    float edge = mix(smoothstep(0.0, 0.0500000007450580596923828125, deep), smoothstep(-0.0599999986588954925537109375, 0.0199999995529651641845703125, deep), field);
    float3 param_2 = rgb / float3(fast::max(alpha, 0.039999999105930328369140625));
    float3 param_3 = in.v_place;
    float3 _1054 = finish_water_frag(param_2, param_3, _24);
    out.colour = float4(_1054, 1.0) * (alpha * edge);
    return out;
}

// sprite, where
struct Frame_sprite_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct sprite_vert_out
{
    float3 v_place [[user(locn0)]];
    float2 v_spot [[user(locn2)]];
    float4 v_ink [[user(locn6)]];
    float4 gl_Position [[position]];
};

struct sprite_vert_in
{
    float3 a_place [[attribute(0)]];
    float2 a_spot [[attribute(1)]];
    float4 a_ink [[attribute(2)]];
};

vertex sprite_vert_out sprite_vert(sprite_vert_in in [[stage_in]], constant Frame_sprite_vert& _33 [[buffer(13)]])
{
    sprite_vert_out out = {};
    out.v_place = in.a_place;
    out.v_spot = in.a_spot;
    out.v_ink = in.a_ink;
    out.gl_Position = _33.eye * float4(in.a_place, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// sprite, what colour
struct Frame_sprite_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct sprite_frag_out
{
    float4 colour [[color(0)]];
};

struct sprite_frag_in
{
    float2 v_spot [[user(locn2)]];
    float4 v_ink [[user(locn6)]];
};

fragment sprite_frag_out sprite_frag(sprite_frag_in in [[stage_in]], texture2d<float> sprites [[texture(8)]], sampler spritesSmplr [[sampler(8)]])
{
    sprite_frag_out out = {};
    float adds = step(1.5, in.v_spot.x);
    float4 t = sprites.sample(spritesSmplr, (in.v_spot - float2(2.0 * adds, 0.0)));
    float a = t.w * in.v_ink.w;
    out.colour = float4((t.xyz * in.v_ink.xyz) * a, a * (1.0 - adds));
    return out;
}

// glass, where
struct Frame_glass_vert
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct glass_vert_out
{
    float3 v_place [[user(locn0)]];
    float2 v_spot [[user(locn2)]];
    float4 v_ink [[user(locn6)]];
    float4 gl_Position [[position]];
};

struct glass_vert_in
{
    float3 a_place [[attribute(0)]];
    float2 a_spot [[attribute(1)]];
    float4 a_ink [[attribute(2)]];
};

vertex glass_vert_out glass_vert(glass_vert_in in [[stage_in]], constant Frame_glass_vert& _40 [[buffer(13)]])
{
    glass_vert_out out = {};
    out.v_place = in.a_place;
    out.v_spot = in.a_spot;
    out.v_ink = in.a_ink;
    out.gl_Position = float4(((in.a_place.x * 2.0) / _40.glass.x) - 1.0, 1.0 - ((in.a_place.y * 2.0) / _40.glass.y), 0.0, 1.0);
    out.gl_Position.z = (out.gl_Position.z + out.gl_Position.w) * 0.5;       // Adjust clip-space for Metal
    return out;
}

// glass, what colour
struct Frame_glass_frag
{
    float4x4 eye;
    float4x4 sun;
    float4 cam;
    float4 hero;
    float4 sunward;
    float4 sunlight;
    float4 skylight;
    float4 bounce;
    float4 haze;
    float4 glass;
};

struct glass_frag_out
{
    float4 colour [[color(0)]];
};

struct glass_frag_in
{
    float3 v_place [[user(locn0)]];
    float2 v_spot [[user(locn2)]];
    float4 v_ink [[user(locn6)]];
};

fragment glass_frag_out glass_frag(glass_frag_in in [[stage_in]], texture2d<float> badge [[texture(9)]], sampler badgeSmplr [[sampler(9)]])
{
    glass_frag_out out = {};
    float z = in.v_place.z;
    float4 t = badge.sample(badgeSmplr, in.v_spot);
    float4 c = in.v_ink;
    float beyond = fast::max(abs(in.v_spot.x) - (z - 100.0), 0.0);
    float d = length(float2(beyond, in.v_spot.y));
    float soft = fwidth(d);
    float near = (fwidth(t.w) * 0.75) + 9.9999997473787516355514526367188e-05;
    if (z > 99.0)
    {
        c.w *= (1.0 - smoothstep(1.0 - (1.5 * soft), 1.0, d));
    }
    else
    {
        if (z > 2.5)
        {
            c.w *= smoothstep(0.17000000178813934326171875 - near, 0.17000000178813934326171875 + near, t.w);
        }
        else
        {
            if (z > 1.5)
            {
                c.w *= smoothstep(0.5 - near, 0.5 + near, t.w);
            }
            else
            {
                if (z > 0.5)
                {
                    c *= t;
                }
            }
        }
    }
    out.colour = float4(c.xyz * c.w, c.w);
    return out;
}

