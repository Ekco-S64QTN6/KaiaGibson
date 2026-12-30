in vec3 vAt;
in vec2 vUV;
flat in vec4 vKind;
flat in vec3 vSize, vOut;
flat in float vLife;
out vec4 oColor;

layout(binding = 0) uniform sampler2DArray uInk;
layout(binding = 1) uniform sampler2DArray uBlock;
layout(binding = 2) uniform sampler2DArray uLight;

// What a pane mirrors: the light at the end of every avenue, and the towers standing in it.
float mirrored(vec3 r, float seed) {
    vec2 d = normalize(r.xz + 1e-5);
    float x = d.x * 11. + d.y * 7. + seed, i = floor(x), f = fract(x);
    float bars = mix(hash(i), hash(i + 1.), smoothstep(.3, .7, f));
    return smoothstep(.45, 1., bars) * exp(-abs(r.y) * 2.6);
}

void main() {
    gTurn = turned(vAt.xz);
    vec3 to = vAt - uEye;
    float dist = length(to), air = fog(dist);
    to /= dist;
    // In the floor: more of it the flatter it is seen, less the higher the thing stands.
    float seen = uMirror > 0. ? (.05 + .55 * pow(max(0., 1. - abs(to.y)), 4.)) * exp(min(vAt.y, 0.) * .16) : 1.;

    if (vKind.z == 1. || vKind.z == 2.) {
        float u = clamp(vUV.x, 0., 1.);
        bool dart = vKind.z == 2.;
        vec3 c = dart ? uDart : mix(uNear, uAway, smoothstep(-.25, .45, vKind.y));
        float close = air * seen * smoothstep(.6, 3., dist);
        if (vSize.z > 1.) {                                 // the ball at its head
            float r2 = dot(vUV, vUV), on = max(0., 1. - r2);
            oColor = vec4((mix(c, vec3(1), .8) * exp(-r2 * 34.) * (dart ? 7. : 4.) + c * exp(-r2 * 7.) * on * (dart ? 1.1 : .5)) * vSize.x * vSize.x * close, 0);
            return;
        }
        // A comet: a hot point, a thin tail that fades, and a little of its light around it.
        float back = (1. - u) * vSize.y, v = abs(vUV.y), wide = dart ? .30 : .22;
        float slim = wide * (.35 + .65 * exp(-back * (dart ? 1.6 : 3.))) * sqrt(clamp(back / .07, .02, 1.));
        float tail = pow(u, dart ? 2.4 : 1.8) * (1. - smoothstep(1. - .05 / vSize.y, 1., u));
        float core = exp(-v * v / (slim * slim)) * tail, halo = exp(-v * v * 5.) * (1. - v) * tail;
        float head = exp(-back * (dart ? 5. : 9.));
        c = c * (core * (dart ? 6. : 2.6) + halo * (dart ? .9 : .30)) + mix(c, vec3(1), .75) * core * head * (dart ? 6. : 3.);
        oColor = vec4(c * vSize.x * close, 0);
        return;
    }

    float seed = vKind.x, w = vSize.x, h = vSize.y, near = vKind.w;
    vec2 px = min(fwidth(vUV) + 1e-5, 9.), uv = clamp(vUV, vec2(0), vSize.z > .5 ? vec2(w) : vec2(w, h));     // a pixel's middle can lie off the face
    float graze = max(0., 1. - abs(dot(to, vOut))), rim = graze * graze * graze;
    vec3 glass = mix(uGlass, uGlass.zyx * vec3(.8, .75, 1.15) + uGlass * .35, vKind.y * .45);
    float lit = wave(vAt.xz);
    vec3 e;                                 // light given off
    float a;                                // light held back

    if (vSize.z > .5) {                     // a roof
        vec2 q = min(uv, w - uv);
        float edge = min(q.x, q.y), p = max(px.x, px.y);
        e = glass * vLife * (.09 + .22 * exp(-edge * 7.)) + uEdge * (stroke(edge, .012, p) * 1.1 + stroke(abs(edge - .055), .004, p) * .35);
        e *= .35 + .65 * near;
        vec2 m = uv - w * .5;
        if (vKind.z > 3.) e += uAway * uBeat * (3.5 * exp(-dot(m, m) * 700.) + .10 * exp(-dot(m, m) * 22.));
        a = .42;
    } else {
        float side = min(uv.x, w - uv.x), y = uv.y;
        // The light comes in at the foot and is caught by every edge.
        e = glass * vLife * (.055 + .15 * rim + .10 * exp(-y * .55)) + (uBase * .30 * exp(-y * 9.) + (uEdge * .55 + uBase * .25) * (.24 * exp(-y * 3.6) + .022 * exp(-y * 1.1))) * (.7 + .3 * vLife);
        e += uEdge * (stroke(side, .011, px.x) * (.42 + .5 * exp(-y * .5)) + exp(-side * 15.) * .035);
        // Thick glass: the edge has a second line a little way in, and light between the two.
        e += (uEdge * stroke(abs(side - .055), .0035, px.x) * .30 + glass * .13 * step(side, .055)) * near;
        // And it shines: what the pane mirrors slides over it as you pass.
        float fres = .05 + .95 * pow(graze, 4.);
        e += (glass * 1.1 + uHaze) * mirrored(reflect(to, vOut), vSize.y) * fres * near;
        e += uEdge * (stroke(h - y, .012, px.y) * .9 + exp(-(h - y) * 5.) * .08 + stroke(y, .012, px.y) * .9);

        // The writing.
        float roll = hash(seed * 3.1);
        float down = (h - y) / 6. + hash(seed * 2.3) + (roll > .72 ? uTime * (.0035 + .006 * roll) * (roll > .86 ? 1. : -1.) : 0.);
        float sheet = seed * 1.7 + floor(down) * 3.7;               // another page every six up
        vec3 at = vec3((uv.x - w * .5) / 1.5 + .5, down, floor(hash(sheet) * float(textureSize(uInk, 0).z)));
        vec2 grad = px / vec2(1.5, 6.) * vec2(1024, 4096);
        float big = max(1., 1. / max(max(grad.x, grad.y), .2));
        float ink = texture(uInk, at).r;
        ink = clamp((ink - .42) * big + .42, 0., 1.) * (.25 + 1.15 * texture(uLight, at).r);
        float id = texture(uBlock, at).r * 255.;
        float who = hash(id * 1.37 + floor(sheet)), tick = uTime * (.05 + .12 * who) + who * 40.;
        float up = .5 + .55 * who + 1.3 * smoothstep(.95, 1., sin(tick * 6.2832)) * step(.35, who);
        up *= who > .95 ? .35 + .65 * step(.4, fract(uTime * 1.7 + who * 9.)) : 1.;
        float scan = fract(uTime * .035 * (.6 + hash(seed * 5.)) + hash(seed * 7.)) * (h + 5.) - 2.;
        up += 1.6 * exp(-abs(y - scan) * 5.) * step(.55, hash(seed * 9.));
        up = up * (.50 + .42 * min(vLife, 2.6)) + lit * 1.4;
        // Far off the letters run together; what is left is their light.
        float soft = clamp(max(grad.x, grad.y) * .22 - .3, 0., 1.);
        vec3 ink3 = mix(uText, vec3(1), clamp((up - 1.) * .3, 0., .6)) * ink * up * (1. + .7 * soft);
        ink3 *= smoothstep(.02, .06, side);
        e += ink3 * mix(.12, 1.0, near);
        e += uEdge * lit * .16 * exp(-y * .5);
        a = near > .5 ? .40 + .20 * exp(-dist * .22) + .36 * rim + .2 * ink : .20;
        e *= mix(.62, 1., near);
    }
    float gone = 1. - smoothstep(uReach * .72, uReach, dist), clear = exp(-dist * uFog);
    oColor = vec4((e * clear + uHaze * (1. - clear) * a) * gone * seen, a * gone);
}
