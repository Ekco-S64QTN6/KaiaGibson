in vec2 vUV;
out vec4 oColor;
layout(binding = 0) uniform sampler2D uFrom;
uniform float uGain;
void main() {
    vec2 p = 1. / vec2(textureSize(uFrom, 0));
    vec3 c = texture(uFrom, vUV).rgb * .25;
    for (int i = 0; i < 4; i++) {
        vec2 o = vec2(i == 0 ? 1 : i == 1 ? -1 : 0, i == 2 ? 1 : i == 3 ? -1 : 0), d = vec2((i & 1) * 2 - 1, (i & 2) - 1);
        c += texture(uFrom, vUV + o * p).rgb * .125 + texture(uFrom, vUV + d * p).rgb * .0625;
    }
    oColor = vec4(c * uGain, 1);
}
