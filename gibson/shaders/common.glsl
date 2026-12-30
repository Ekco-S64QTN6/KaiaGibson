#version 450 core
uniform float uMirror;
layout(std140, binding = 0) uniform Common {        // render.py fills it, in this order, once a view
    mat4 uView;                 // to the screen
    vec3 uEye;   float uTime;
    vec3 uGlass; float uPixel;  // a pixel's size at distance 1
    vec3 uText;  float uFog;
    vec3 uEdge;  float uReach;
    vec3 uTrace; float uBeat;
    vec3 uPin;   float uSpare1;
    vec3 uBase;  float uSpare2;
    vec3 uHaze;  float uSpare3;
    vec3 uNear;  float uSpare4;
    vec3 uAway;  float uSpare5;
    vec3 uDart;  float uSpare6;
    vec4 uWave;                 // a ring of light going out over the ground: middle, radius, strength
};

float hash(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
float fog(float d) { return exp(-d * uFog) * (1. - smoothstep(uReach * .72, uReach, d)); }
float wave(vec2 p) { float d = distance(p, uWave.xy) - uWave.z; return uWave.w * exp(-d * d * 1.6) + uWave.w * .35 * exp(min(d, 0.) * .35) * step(d, 0.); }
// A line of half width w at distance d, never thinner than a pixel, only fainter.
float stroke(float d, float w, float px) { float h = max(w, px * .55); return clamp((h - d) / px + .5, 0., 1.) * w / h; }
