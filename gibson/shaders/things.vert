struct Thing { vec4 a, b; };
layout(std430, binding = 0) readonly buffer Things { Thing thing[]; };

uniform int uFirst;

out vec3 vAt;
out vec2 vUV;
flat out vec4 vKind;            // seed, hue, what it is, 1 for a face turned this way
flat out vec3 vSize;            // width, height, 1 for a roof
flat out vec3 vOut;             // the way the face looks
flat out float vLife;           // how much light a tower holds

const vec2 Q[6] = vec2[6](vec2(0, 0), vec2(1, 0), vec2(1, 1), vec2(0, 0), vec2(1, 1), vec2(0, 1));
const vec3 N[5] = vec3[5](vec3(1, 0, 0), vec3(-1, 0, 0), vec3(0, 0, 1), vec3(0, 0, -1), vec3(0, 1, 0));

void main() {
    Thing q = thing[gl_InstanceID + uFirst];
    int v = gl_VertexID;
    vec2 c = Q[v % 6];
    vec3 eye = vec3(uEye.x, uEye.y * (uMirror > 0. ? -1. : 1.), uEye.z), p;
    gl_Position = vec4(0);
    vOut = vec3(0);
    vLife = 1.;
    if (q.b.w == 1. || q.b.w == 2.) {                       // a streak
        if (v >= 12) return;
        vec3 way = q.b.z < .5 ? vec3(0, 0, 1) : vec3(1, 0, 0), mid = vec3(q.a.x, q.a.w, q.a.y);
        vec3 tail = mid - way * q.a.z * .5, head = mid + way * q.a.z * .5;
        p = mix(tail, head, c.x);
        vec3 to = p - eye;
        float half_ = max(q.b.y, length(to) * uPixel * .8) * 4.;
        p += normalize(cross(way, to)) * (c.y * 2. - 1.) * half_;
        vUV = vec2(c.x, c.y * 2. - 1.);
        vSize = vec3(min(1., q.b.y * 4. / half_), abs(q.a.z), 0);
        vKind = vec4(q.b.x, dot(normalize(mid - eye), way * sign(q.a.z)), q.b.w, 1);
        if (v >= 6) {                                       // its head: a ball of light, from wherever it is seen
            vec3 at = head - way * sign(q.a.z) * q.b.y, d = normalize(at - eye), r = normalize(cross(d, vec3(0, 1, 0))), u = cross(r, d);
            float big = q.b.y * (q.b.w == 2. ? 7. : 5.), size = max(big, distance(at, eye) * uPixel * 1.5);
            vUV = c * 2. - 1.;
            p = at + (r * vUV.x + u * vUV.y) * size;
            vSize = vec3(big / size, abs(q.a.z), 2);
        }
    } else {                                                // a tower: the far faces first, then the near ones
        int f = (v / 6) % 5;
        vec3 n = N[f], r = f == 4 ? vec3(1, 0, 0) : cross(-n, vec3(0, 1, 0));
        float w = q.a.z, h = q.a.w;
        vec3 mid = vec3(q.a.x, 0, q.a.y);
        p = f == 4 ? mid + vec3((c.x * 2. - 1.) * w, h, (c.y * 2. - 1.) * w) : mid + n * w + r * (c.x * 2. - 1.) * w + vec3(0, c.y * h, 0);
        bool near = dot(n, eye - (f == 4 ? mid + vec3(0, h, 0) : mid + n * w)) > 0.;
        if (near != (v >= 30)) return;
        vUV = f == 4 ? c * 2. * w : vec2(c.x * 2. * w, p.y);
        vSize = vec3(2. * w, f == 4 ? 2. * w : h, f == 4 ? 1 : 0);
        vKind = vec4(q.b.x + float(f) * 17.3, q.b.y, q.b.w, near ? 1 : 0);
        vOut = n;
        float k = hash(q.b.x * 1.93 + 4.1);
        vLife = k < .30 ? .35 + k : k < .78 ? .75 + .8 * (k - .3) : 1.8 + 8. * (k - .78);
    }
    if (uMirror > 0.) { p.y = -p.y; vOut.y = -vOut.y; }
    vAt = p;
    gl_Position = uView * vec4(p, 1);
}
