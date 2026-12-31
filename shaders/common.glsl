#version 300 es
precision highp float;
precision highp int;
precision highp sampler2DShadow;

// The light and the camera of this frame. game/scene.blood fills it in, in this order.
layout(std140) uniform Frame {
    mat4 eye;      // world to screen
    mat4 sun;      // world to the shadow picture
    vec4 cam;      // where the camera is, and the time in seconds
    vec4 hero;     // where the player's car is, and how far the light around it reaches
    vec4 sunward;  // direction to the sun, and how dark shadows are
    vec4 sunlight; // colour
    vec4 skylight; // colour of light from above
    vec4 bounce;   // colour of light from the ground
    vec4 haze;     // colour of distance, and how much of it
    vec4 glass;    // screen width and height in points, points per unit, overhead fade
};
