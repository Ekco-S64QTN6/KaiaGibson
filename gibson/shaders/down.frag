in vec2 vUV;
out vec4 oColor;
layout(binding = 0) uniform sampler2D uFrom;
uniform float uFirst;
vec3 t(vec2 o) { vec3 c = min(max(texture(uFrom, vUV + o / vec2(textureSize(uFrom, 0))).rgb, vec3(0)), vec3(400)); return uFirst > 0. ? c / (1. + max(c.r, max(c.g, c.b)) * .12) : c; }
void main() {                           // 13 taps, as in Call of Duty's (Jimenez, 2014): nothing shimmers
    vec3 c = t(vec2(0)) * .125 + (t(vec2(-2, 2)) + t(vec2(2, 2)) + t(vec2(-2, -2)) + t(vec2(2, -2))) * .03125;
    c += (t(vec2(0, 2)) + t(vec2(-2, 0)) + t(vec2(2, 0)) + t(vec2(0, -2))) * .0625 + (t(vec2(-1, 1)) + t(vec2(1, 1)) + t(vec2(-1, -1)) + t(vec2(1, -1))) * .125;
    oColor = vec4(c, 1);
}
