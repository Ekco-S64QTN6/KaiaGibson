in vec2 vUV;
out vec4 oColor;
layout(binding = 0) uniform sampler2D uFrom;
uniform float uGain;
void main() { oColor = vec4(min(max(texture(uFrom, vUV).rgb, vec3(0)), vec3(400)) * uGain, 1); }
