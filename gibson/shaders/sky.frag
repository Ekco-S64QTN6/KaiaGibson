in vec2 vUV;
out vec4 oColor;
uniform mat3 uLook;                     // right, up, ahead
uniform vec2 uTan;
void main() {
    gTurn = smoothstep(.35, 1., uWave.z / uReach);
    vec3 d = normalize(uLook * vec3((vUV * 2. - 1.) * uTan, 1));
    float flat_ = length(d.xz), up = d.y / flat_, end = uEye.y / uReach;     // `end`: where the city stops, below the horizon
    vec3 c = uHaze * (up > 0. ? 1.5 * exp(-up * 13.) + .10 * exp(-up * 2.5) : 1.5 * exp(-max(0., -up - end) * 13.));
    // The rest of it: more towers, farther and farther off, as deep in the haze as they are far.
    if (up > -end * 1.4 && up < .2) {
        float az = atan(d.x, d.z);
        for (int i = 4; i >= 0; i--) {
            float far = uReach * (1. + .42 * float(i) + .06 * float(i * i)), n = floor(6.2831853 * far / 2.7);
            float at = (az / 6.2831853 + .5) * n, cell = floor(at), k = hash(cell + float(i) * 91.7), x = fract(at), px = n / 6.2831853 * uPixel;
            float h = 4.5 + 5. * hash(floor(cell / 9.) + float(i) * 13.) + 2. * k + 4.5 * step(.95, k);
            float y = up * far + uEye.y, on = smoothstep(.5 + px, .5 - px, abs(x - .5) / .62) * smoothstep(px, -px, y - h) * step(0., y);
            float rows = hash(floor(y * 5.) + cell * 7.3), clear = exp(-float(i) * .55);
            vec3 t = uHaze * (1.15 + .25 * float(i)) + (uGlass * (.05 + .20 * exp(-y * .6)) + uText * .035 * rows + uEdge * .10 * smoothstep(.12, 0., h - y)) * clear * .55;
            c = mix(c, t, on * (.9 - .12 * float(i)) * step(.08, k));
        }
    }
    oColor = vec4(c, 1);
}
