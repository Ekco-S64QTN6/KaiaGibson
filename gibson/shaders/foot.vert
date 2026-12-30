struct Thing { vec4 a, b; };
layout(std430, binding = 0) readonly buffer Things { Thing thing[]; };
out vec3 vAt;
out vec2 vUV;
flat out vec2 vSize;
void main() {
    Thing q = thing[gl_InstanceID];
    int v = gl_VertexID;
    vec2 c = vec2((v == 1 || v == 2 || v == 4) ? 1. : -1., (v == 2 || v == 4 || v == 5) ? 1. : -1.);
    gl_Position = vec4(0);
    if (q.b.w == 1.) return;
    float wide = q.b.w == 2. ? 1.6 : q.a.z + 1.7;
    vUV = c * wide;
    vSize = vec2(q.b.w == 2. ? -1. : q.a.z, q.b.x);
    vec2 mid = q.a.xy;
    if (q.b.w == 2.) mid += (q.b.z < .5 ? vec2(0, 1) : vec2(1, 0)) * q.a.z * .45;
    vAt = vec3(mid.x + vUV.x, 0, mid.y + vUV.y);
    gl_Position = uView * vec4(vAt, 1);
}
