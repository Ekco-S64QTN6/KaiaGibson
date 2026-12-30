#version 450 core
uniform float uMirror;
layout(std140, binding = 0) uniform Common {        // render.py fills it, in this order, once a view
    mat4 uView;                 // to the screen
    vec3 uEye; float uTime;
    float uPixel, uFog, uReach, uBeat;                  // uPixel: a pixel's size at distance 1
    vec4 uWave;                 // a ring of light going out over the ground: middle, radius, strength
    vec4 uMoods[20];            // the light the city is in, and the one it is changing to
};
// Where the ring has passed, the city is in its new light. Every main() that uses a colour says where it is.
float gTurn = 0.;
float turned(vec2 p) { return 1. - smoothstep(uWave.z - 1.6, uWave.z + .4, distance(p, uWave.xy)); }
#define uGlass mix(uMoods[0].rgb, uMoods[10].rgb, gTurn)
#define uText mix(uMoods[1].rgb, uMoods[11].rgb, gTurn)
#define uEdge mix(uMoods[2].rgb, uMoods[12].rgb, gTurn)
#define uTrace mix(uMoods[3].rgb, uMoods[13].rgb, gTurn)
#define uPin mix(uMoods[4].rgb, uMoods[14].rgb, gTurn)
#define uBase mix(uMoods[5].rgb, uMoods[15].rgb, gTurn)
#define uHaze mix(uMoods[6].rgb, uMoods[16].rgb, gTurn)
#define uNear mix(uMoods[7].rgb, uMoods[17].rgb, gTurn)
#define uAway mix(uMoods[8].rgb, uMoods[18].rgb, gTurn)
#define uDart mix(uMoods[9].rgb, uMoods[19].rgb, gTurn)

float hash(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
float fog(float d) { return exp(-d * uFog) * (1. - smoothstep(uReach * .72, uReach, d)); }
float wave(vec2 p) { float d = distance(p, uWave.xy) - uWave.z; return uWave.w * exp(-d * d * 1.6) + uWave.w * .35 * exp(min(d, 0.) * .35) * step(d, 0.); }
// A line of half width w at distance d, never thinner than a pixel, only fainter.
float stroke(float d, float w, float px) { float h = max(w, px * .55); return clamp((h - d) / px + .5, 0., 1.) * w / h; }
