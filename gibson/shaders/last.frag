in vec2 vUV;
out vec4 oColor;
layout(binding = 0) uniform sampler2D uFrom;
layout(binding = 1) uniform sampler2D uGlow;
uniform float uFade, uNow;
void main() {
    vec3 c = texture(uFrom, vUV).rgb + texture(uGlow, vUV).rgb * .11;
    vec2 q = vUV - .5;
    c *= 1. - dot(q, q) * .75;
    c = 1. - exp(-c * 1.6);                                    // like film: what is too bright goes white
    c = mix(c, c * c * (3. - 2. * c), .35) * uFade;
    float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy + uNow * 5.588, vec2(.06711056, .00583715))));
    oColor = vec4(c + (n - .5) / 255., 1);
}
