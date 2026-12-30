in vec3 vAt;
in vec2 vUV;
flat in vec4 vLine;
flat in vec3 vColor;
flat in float vWorld;
out vec4 oColor;

void main() {
    float dist = distance(vAt, uEye), line, px, s = vUV.x;
    if (vLine.z > 0.) {
        float d = abs(length(vUV) - vLine.z);
        line = stroke(d, vLine.x, fwidth(length(vUV)) + 1e-5);
    } else {
        line = stroke(abs(vUV.y), vLine.x, fwidth(vUV.y) + 1e-5) * (1.25 - .55 * min(1., abs(vUV.y) / vLine.x));
        if (vLine.w < .5) s = vWorld > .5 ? vAt.x : vAt.z;      // the avenues' lines run on from square to square
    }
    // Light running along it.
    float seed = vLine.y, run = 0.;
    if (vLine.z == 0.) {
        float gap = vLine.w < .5 ? 24. : 5. + 9. * hash(seed), go = (hash(seed * 7.) - (vLine.w < .5 ? .5 : -.4)) * (vLine.w < .5 ? 11. : 2.6);
        float at = fract((s - uTime * go) / gap * sign(go) + seed * 13.) * gap;
        at = gap - at;                                          // how far behind the head
        run = exp(-at * (vLine.w < .5 ? 1.1 : 2.8)) * step(.35, hash(seed * 3.));
    }
    vec3 c = vColor * (.52 + 4. * run + 5. * wave(vAt.xz)) + vec3(1.3) * pow(run, 5.);
    oColor = vec4(c * line * fog(dist), 0);
}
