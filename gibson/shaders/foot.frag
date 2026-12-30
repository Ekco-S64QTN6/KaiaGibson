in vec3 vAt;
in vec2 vUV;
flat in vec2 vSize;
out vec4 oColor;
void main() {                           // what a tower, or a dart going by, throws on the ground
    gTurn = turned(vAt.xz);
    float air = fog(distance(vAt, uEye));
    if (vSize.x < 0.) {
        float d = length(vUV);
        oColor = vec4(uDart * .5 * exp(-d * d * 3.5) * air, 0);
        return;
    }
    vec2 q = abs(vUV) - vSize.x;
    float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.);
    float out_ = d > 0. ? .13 * exp(-d * 3.4) * (1. - smoothstep(.9, 1.7, d)) : 0.;
    float in_ = d <= 0. ? .16 + .16 * exp(d * 5.) : 0.;
    oColor = vec4(((uGlass * .8 + uTrace * .22) * out_ + (uBase * .38 + uEdge * .30 + uGlass * .4) * in_) * air, 0);
}
