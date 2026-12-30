struct Seg { vec4 ab, m, s, k; };       // ends; the corners' slants; length so far x2, half width, colour; seed, ring?, rank, light
layout(std430, binding = 1) readonly buffer Segs { Seg seg[]; };
layout(std430, binding = 2) readonly buffer Squares { vec4 square[]; };
uniform int uCount, uStride;

out vec3 vAt;
out vec2 vUV;                           // along, across (or, on a ring, from its middle)
flat out vec4 vLine;                    // half width, seed, ring's radius or 0, rank
flat out vec3 vColor;
flat out float vWorld;

vec2 turn(vec2 p, int o) { if ((o & 1) > 0) p.x = -p.x; if ((o & 2) > 0) p.y = -p.y; return (o & 4) > 0 ? p.yx : p; }

void main() {
    vec4 sq = square[gl_InstanceID / uCount];
    Seg q = seg[int(sq.z) * uStride + gl_InstanceID % uCount];
    int o = int(sq.w), v = gl_VertexID;
    float end = (v == 1 || v == 2 || v == 4) ? 1. : 0., side = (v == 2 || v == 4 || v == 5) ? 1. : -1., w = q.s.z;
    gl_Position = vec4(0);
    if (w == 0.) return;
    vec2 p, across;
    bool ring = q.k.y > .5;
    if (ring) {
        p = turn(q.ab.xy, o);
    } else {
        p = turn(end > .5 ? q.ab.zw : q.ab.xy, o);
        across = turn(end > .5 ? q.m.zw : q.m.xy, o);
    }
    vec3 at = vec3(p.x + sq.x, 0, p.y + sq.y), to = at - uEye;
    float dist = length(to);
    vec2 ahead = normalize(to.xz + 1e-6);
    if (ring) {
        float r = q.ab.z + w, pad = dist * uPixel * 1.5 / max(abs(to.y) / dist, .08);
        vec2 c = vec2(end * 2. - 1., side) * (r + pad);
        p += c;
        vUV = c;
        vLine = vec4(w, q.k.x, q.ab.z, 1);
    } else {
        // How much ground a pixel covers, measured across the line.
        vec2 n = normalize(across), f = vec2(dot(n, ahead) / max(abs(to.y) / dist, .03), dot(n, vec2(-ahead.y, ahead.x)));
        float px = dist * uPixel * length(f), wide = max(w, px * .55) + px;
        p += across * side * wide;
        vUV = vec2(mix(q.s.x, q.s.y, end), side * wide);
        vLine = vec4(w, q.k.x, 0, q.k.z);
    }
    gTurn = turned(at.xz);
    vWorld = (o & 4) > 0 ? 1. : 0.;
    vColor = (q.s.w < .5 ? uTrace : q.s.w < 1.5 ? mix(uTrace, uPin, .8) : q.s.w < 2.5 ? uTrace * .4 : uAway) * q.k.w;
    vAt = vec3(p.x + sq.x, 0, p.y + sq.y);
    gl_Position = uView * vec4(vAt, 1);
}
