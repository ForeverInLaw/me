// What the block of flats is painted with: the shaders of its rooms, its street
// and the blocks behind it, and the lit material of all the rest, which also
// catches the light the windows and the street lamps throw. That light is
// summed per pixel from the year itself, so it changes with every window.

import * as THREE from '../../libs/three/three.min.js';
import { LAMPS, GROUND, TODAY } from './block-measures.js';

// ── what every material knows ──

const CELLS = /* glsl */ `
uniform sampler2D uDays;
uniform float uWeeks;
uniform float uLit;
uniform vec2 uToday;
uniform vec3 uHover;
uniform float uDawn;
const float FLOORS = 7.0;
const vec3 TUNGSTEN = vec3(1.0, 0.50, 0.16);
const vec3 WARM = vec3(1.0, 0.66, 0.33);
const vec3 TUBE = vec3(0.62, 0.92, 0.84);
const vec3 TELLY = vec3(0.30, 0.48, 1.0);
const vec3 PHYTO = vec3(1.0, 0.16, 0.66);
const vec3 SODIUM = vec3(1.0, 0.47, 0.13);

float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), u.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), u.x), u.y);
}
float fbm(vec2 p) {
    return noise(p) * 0.55 + noise(p * 2.3 + 7.1) * 0.3 + noise(p * 5.1 + 3.7) * 0.15;
}
bool isToday(vec2 cell) { return distance(cell, uToday) < 0.5; }
vec2 dayAt(vec2 cell) {
    vec2 at = vec2(cell.x + 0.5, FLOORS - 0.5 - cell.y) / vec2(uWeeks, FLOORS);
    vec2 inside = step(vec2(0), at) * step(at, vec2(1));
    return texture2D(uDays, at).rg * vec2(4.0, 1.0) * inside.x * inside.y;
}
bool isLoggia(float column) { return mod(column, 4.0) == 1.0 && column != uToday.x; }
vec4 openingOf(float column) { return isLoggia(column) ? vec4(0.07, 0.10, 0.93, 0.90) : vec4(0.19, 0.24, 0.81, 0.82); }
vec3 lampOf(vec2 cell) {
    if (dayAt(cell).g > 0.5) return PHYTO;
    float h = hash(cell + 3.3);
    return h < 0.52 ? TUNGSTEN : h < 0.80 ? WARM : h < 0.92 ? TUBE : TELLY;
}
float powerOf(vec2 cell) {
    float level = dayAt(cell).r;
    float power = level < 0.5 ? 0.0 : 0.16 + 0.064 * level * level;
    if (isToday(cell)) power = 1.0;
    float on = smoothstep(0.0, 0.5, uLit - cell.x - hash(cell + 9.1) * 7.0);
    float hover = distance(cell, uHover.xy) < 0.5 ? uHover.z : 0.0;
    return (power * on + hover * 0.5) * (1.0 - 0.76 * uDawn);
}
vec3 haze() { return mix(vec3(0.300, 0.115, 0.045), vec3(0.72, 0.52, 0.44), uDawn); }
vec3 inHaze(vec3 col, vec3 at) { return mix(haze(), col, exp(-max(distance(at, cameraPosition) - 14.0, 0.0) * mix(0.0085, 0.0035, uDawn))); }

// What the windows around throw on a surface at p facing n.
vec3 spill(vec3 p, vec3 n) {
    if (p.y > 7.6 || p.z > 1.2) return vec3(0);
    vec3 sum = vec3(0);
    vec2 cell = floor(p.xy);
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        vec2 c = cell + vec2(x, y);
        float power = powerOf(c);
        if (power <= 0.0) continue;
        vec4 r = openingOf(c.x);
        vec2 q = p.xy - c;
        float away = length(vec3(max(max(r.xy - q, q - r.zw), 0.0), max(p.z, 0.0) * 0.7));
        sum += lampOf(c) * power * exp(-away * 8.0);
    }
    // The wall itself only catches what bounces about; what faces the glass gets all of it.
    float facing = n.z > 0.5 ? (p.z > 0.03 ? 0.03 : 0.24) : n.z < -0.5 ? 1.1 : 0.62;
    return sum * facing;
}

// The street lamps, near enough to matter.
vec3 street(vec3 p, vec3 n) {
    vec3 sum = vec3(0);
    float first = floor((p.x - uToday.x - 4.5) / ${LAMPS.every.toFixed(1)} + 0.5);
    for (int i = -1; i <= 1; i++) {
        vec3 to = vec3(uToday.x + 4.5 + (first + float(i)) * ${LAMPS.every.toFixed(1)}, ${(LAMPS.height + GROUND - 0.12).toFixed(2)}, ${(LAMPS.z - 0.75).toFixed(2)}) - p;
        float d2 = dot(to, to);
        sum += SODIUM * max(dot(n, to) / sqrt(d2), 0.0) / (0.5 + d2);
    }
    return sum * 2.6 * (1.0 - uDawn);
}
`;

export const MASONRY = /* glsl */ `
{
    vec3 a = abs(vN);
    vec2 p = a.z > 0.5 ? vAt.xy : a.x > 0.5 ? vAt.zy : vAt.xz;
    float foot = max(length(dFdx(vAt)), length(dFdy(vAt)));
    float tone = 0.88 + 0.36 * (fbm(p * 3.0) - 0.5) + 0.16 * (hash(floor(vAt.xy) + 21.0) - 0.5);
    // Rain runs down from the sills, and dirt gathers under the seams.
    tone -= 0.22 * smoothstep(0.45, 0.85, noise(vec2(p.x * 16.0, p.y * 1.4)));
    float near = 1.0 - smoothstep(0.004, 0.02, foot);
    vec2 tile = fract(p * 20.0) - 0.5;
    near *= step(0.5, a.z);
    tone += 0.12 * near * (hash(floor(p * 20.0) + 31.0) - 0.5);
    tone -= 0.16 * near * smoothstep(0.42, 0.48, max(abs(tile.x), abs(tile.y)));
    float close = 1.0 - smoothstep(0.002, 0.008, foot);
    tone += close * (0.16 * (noise(p * 160.0) - 0.5) + 0.12 * (noise(p * 420.0) - 0.5) - 0.20 * smoothstep(0.80, 0.92, noise(p * 70.0)));
    diffuseColor.rgb *= max(tone, 0.05);
}`;

/** A lit material that also catches the windows, the lamps and the haze. */
export function painted(uniforms, options, paint = '') {
    const material = new THREE.MeshStandardMaterial({ roughness: 0.92, ...options });
    material.onBeforeCompile = (shader) => {
        Object.assign(shader.uniforms, uniforms);
        shader.vertexShader = shader.vertexShader
            .replace('#include <common>', '#include <common>\nvarying vec3 vAt;\nvarying vec3 vN;')
            .replace('#include <project_vertex>', /* glsl */ `#include <project_vertex>
                vec4 placed = vec4(transformed, 1.0);
                vec3 faces = objectNormal;
                #ifdef USE_INSTANCING
                    placed = instanceMatrix * placed;
                    faces = mat3(instanceMatrix) * faces;
                #endif
                vAt = (modelMatrix * placed).xyz;
                vN = normalize(mat3(modelMatrix) * faces);`);
        shader.fragmentShader = shader.fragmentShader
            .replace('#include <common>', `#include <common>\nvarying vec3 vAt;\nvarying vec3 vN;\n${CELLS}`)
            .replace('#include <color_fragment>', `#include <color_fragment>\n${paint}`)
            .replace('#include <emissivemap_fragment>', /* glsl */ `#include <emissivemap_fragment>
                vec3 outward = normalize(vN) * (gl_FrontFacing ? 1.0 : -1.0);
                totalEmissiveRadiance += diffuseColor.rgb * (spill(vAt, outward) + street(vAt, outward));`)
            .replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.rgb = inHaze(gl_FragColor.rgb, vAt);');
    };
    material.customProgramCacheKey = () => paint;
    return material;
}

const PLACED = /* glsl */ `
varying vec3 vAt;
void main() {
    vec4 placed = vec4(position, 1.0);
    #ifdef USE_INSTANCING
        placed = instanceMatrix * placed;
    #endif
    placed = modelMatrix * placed;
    vAt = placed.xyz;
    gl_Position = projectionMatrix * viewMatrix * placed;
}`;
const DEVELOPED = '#include <tonemapping_fragment>\n#include <colorspace_fragment>';

// ── the rooms ──

const PANES = /* glsl */ `
varying vec3 vAt;
${CELLS}
const float DEPTH = 0.9;

vec3 leaveBox(vec3 o, vec3 d, vec3 lo, vec3 hi, out vec3 normal) {
    vec3 t3 = (mix(lo, hi, step(0.0, d)) - o) / d;
    float t = min(t3.x, min(t3.y, t3.z));
    normal = -sign(d) * step(t3, vec3(t + 1e-5));
    return o + d * t;
}
float inside(vec2 p, vec4 r) {
    vec2 w = vec2(0.008);
    vec2 s = smoothstep(r.xy - w, r.xy + w, p) * smoothstep(r.zw + w, r.zw - w, p);
    return s.x * s.y;
}
vec3 room(vec2 cell, vec3 o, vec3 d, vec4 opening) {
    float power = powerOf(cell) * 1.55;
    // With the light off there is what comes in from the street.
    vec3 lamp = lampOf(cell) * power + mix(vec3(0.045, 0.028, 0.020), vec3(0.20, 0.17, 0.16), uDawn);
    float h = hash(cell + 1.7), h2 = hash(cell + 5.9), h3 = hash(cell + 8.2);
    vec3 n;
    vec3 p = leaveBox(o, d, vec3(0.03, 0.03, -DEPTH), vec3(0.97, 0.97, 0.0), n);
    vec3 bulb = vec3(0.5, 0.80, -DEPTH * 0.5);
    vec3 to = bulb - p;
    float light = (0.35 + 0.65 * max(dot(n, normalize(to)), 0.0)) / (0.55 + 5.0 * dot(to, to));
    vec3 paper = mix(vec3(0.75, 0.62, 0.48), vec3(0.50, 0.62, 0.60), h2);
    paper *= 0.92 + 0.08 * step(0.5, fract((abs(n.z) > 0.5 ? p.x : p.z) * 14.0));
    if (n.y > 0.5) paper *= 0.45;
    if (n.z > 0.5) {
        float side = h3 < 0.5 ? 0.06 : 0.60;
        paper *= 1.0 - 0.72 * step(h, 0.7) * inside(p.xy, vec4(side, 0.03, side + 0.32, 0.50 + h2 * 0.2));
        paper *= 1.0 - 0.5 * step(0.6, h) * inside(p.xy, vec4(0.42, 0.52, 0.62, 0.70));
    }
    vec3 col = paper * lamp * light * 2.6;

    // The shade under the ceiling, a ball where the ray passes nearest to it.
    float along = dot(bulb - o, d);
    float past = length(o + d * along - bulb);
    col = mix(col, lamp * mix(0.6, 3.2, min(power * 2.0, 1.0)), smoothstep(0.075, 0.06, past) * step(0.0, along));
    col += lamp * min(power * 2.0, 1.0) * 0.12 / (1.0 + 160.0 * past * past);

    // Curtains hang just inside the glass, drawn as far as whoever lives there likes.
    vec2 g = o.xy + d.xy * (0.06 / max(-d.z, 0.05));
    float drawn = h2 < 0.22 ? 0.5 : 0.04 + 0.16 * h;
    float fromSide = min(g.x - opening.x, opening.z - g.x) / (opening.z - opening.x);
    float cloth = smoothstep(drawn + 0.01, drawn - 0.01, fromSide + 0.012 * sin(g.y * 9.0 + h * 6.0));
    float folds = 0.72 + 0.28 * sin(g.x * 85.0 + sin(g.y * 5.0) * 0.8);
    vec3 fabric = mix(vec3(0.95, 0.80, 0.62), vec3(0.78, 0.38, 0.30), step(0.72, h3));
    col = mix(col, fabric * lamp * folds * (0.45 + 0.35 * g.y), cloth * 0.92);
    return col;
}
void main() {
    vec2 cell = floor(vAt.xy);
    vec2 f = vAt.xy - cell;
    vec3 d = normalize(vAt - cameraPosition);
    vec3 col = room(cell, vec3(f, 0.0), d, openingOf(cell.x));
    // The glass: no pane hangs quite straight, so each shows another bit of the sky.
    vec3 tilt = normalize(vec3((hash(cell + 2.2) - 0.5) * 0.10 + (noise(vAt.xy * 5.0) - 0.5) * 0.02, (hash(cell + 4.4) - 0.5) * 0.08, 1.0));
    vec3 r = reflect(d, tilt);
    float fresnel = 0.05 + 0.95 * pow(1.0 - max(dot(-d, tilt), 0.0), 4.0);
    vec3 sky = mix(haze() * 1.25, mix(vec3(0.110, 0.032, 0.022), vec3(0.52, 0.42, 0.38), uDawn), smoothstep(0.0, 0.7, r.y));
    sky += SODIUM * 0.25 * (1.0 - uDawn) * exp(-abs(r.y + 0.04) * 16.0);
    col = col * (1.0 - fresnel) + sky * fresnel + vec3(0.012, 0.007, 0.004);
    gl_FragColor = vec4(inHaze(col, vAt), 1.0);
    ${DEVELOPED}
}`;

const TODAYS_ROOM = /* glsl */ `
varying vec3 vAt;
uniform sampler2D uCover;
uniform float uCoverOn;
${CELLS}
const vec3 LO = vec3(${TODAY.lo.join(', ')});
const vec3 HI = vec3(${TODAY.hi[0]}, ${TODAY.hi[1]}, 0.0);
const vec2 POSTER = vec2(${TODAY.poster.join(', ')});
void main() {
    vec3 p = vAt - vec3(uToday, 0.0);
    vec3 toLo = abs(p - LO), toHi = abs(p - HI);
    vec3 n = step(toLo, vec3(0.002)) - step(toHi, vec3(0.002));
    vec3 mean = textureLod(uCover, vec2(0.5, 0.35), 5.0).rgb;
    float grey = dot(mean, vec3(0.333));
    mean = max(mix(vec3(grey), mean, 2.4), 0.0) / max(grey, 0.08);
    vec3 tint = mix(TUNGSTEN, mean * vec3(0.80, 0.86, 1.05), uCoverOn);
    vec3 from = vec3(POSTER, LO.z + 0.12) - p;
    float glow = 1.0 / (1.0 + 7.0 * dot(from, from));
    vec3 paint = n.y > 0.5 ? vec3(0.32, 0.27, 0.25) : vec3(0.52, 0.52, 0.58);
    vec3 col = paint * (tint * glow * glow * 0.46 + vec3(0.030, 0.018, 0.010));
    vec3 edge = min(p - LO, HI - p) + step(vec3(0.5), abs(n)) * 9.0;
    col *= 0.45 + 0.55 * smoothstep(0.0, 0.55, min(edge.x, min(edge.y, edge.z)));
    if (n.z > 0.5) {
        vec2 q = (p.xy - POSTER) / ${(TODAY.size / 2).toFixed(3)};
        float rim = max(abs(q.x), abs(q.y));
        col += tint * 0.55 * exp(-7.0 * max(rim - 1.0, 0.0));
        if (rim < 1.0) col = mix(TUNGSTEN * 0.9, pow(texture2D(uCover, vec2(q.x, -q.y) * 0.5 + 0.5).rgb, vec3(2.2)), uCoverOn);
    }
    col *= smoothstep(0.0, 1.0, uLit - uToday.x) * (1.0 - 0.6 * uDawn);
    gl_FragColor = vec4(inHaze(col + paint * vec3(0.24, 0.20, 0.18) * uDawn, vAt), 1.0);
    ${DEVELOPED}
}`;

// ── the street ──

export const WET = {
    name: 'WetAsphalt',
    uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null } },
    vertexShader: /* glsl */ `
uniform mat4 textureMatrix;
varying vec4 vMirror;
varying vec3 vAt;
void main() {
    vMirror = textureMatrix * vec4(position, 1.0);
    vAt = (modelMatrix * vec4(position, 1.0)).xyz;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`,
    fragmentShader: /* glsl */ `
uniform sampler2D tDiffuse;
varying vec4 vMirror;
varying vec3 vAt;
${CELLS}
void main() {
    vec2 p = vAt.xz;
    float away = distance(vAt, cameraPosition);
    float puddle = smoothstep(0.42, 0.64, fbm(p * vec2(0.55, 0.9)));
    float grit = noise(p * 38.0) * (1.0 - smoothstep(6.0, 22.0, away));
    vec2 at = vMirror.xy / vMirror.w;
    at.x += (noise(p * 7.0) - 0.5) * mix(0.030, 0.004, puddle);
    // Rough ground smears what it mirrors, upright.
    float smear = mix(0.055, 0.006, puddle);
    vec3 mirror = vec3(0);
    for (int i = 0; i < 7; i++) {
        float k = (float(i) + hash(gl_FragCoord.xy)) / 7.0 - 0.5;
        vec4 seen = texture2D(tDiffuse, at + vec2(0.0, k * smear));
        mirror += mix(haze() * 0.8, seen.rgb, seen.a) / 7.0;
    }
    float glance = 1.0 - max(normalize(cameraPosition - vAt).y, 0.0);
    float shine = mix(0.10, 0.72, puddle) * (0.25 + 0.75 * pow(glance, 3.0));
    vec3 evening = mix(vec3(0.090, 0.042, 0.026), vec3(0.42, 0.40, 0.46), uDawn);
    vec3 asphalt = vec3(0.17, 0.17, 0.18) * (0.7 + 0.5 * grit) * mix(1.0, 0.45, puddle);
    vec3 col = asphalt * (evening + street(vAt, vec3(0, 1, 0)) * 1.4) + mirror * shine;
    gl_FragColor = vec4(mix(haze() * 0.62, col, exp(-away * 0.012)), 1.0);
    ${DEVELOPED}
}`,
};

const FAR_BLOCKS = /* glsl */ `
varying vec3 vAt;
${CELLS}
void main() {
    vec2 g = vec2((vAt.x + vAt.z) * 0.9, vAt.y * 0.9);
    float lit = step(0.80, hash(floor(g))) * step(0.35, fract(g.x)) * step(0.4, fract(g.y)) * (1.0 - uDawn);
    vec3 col = haze() * 0.42 + mix(TUNGSTEN, WARM, hash(floor(g) + 5.0)) * lit * 0.30;
    gl_FragColor = vec4(inHaze(col, vAt), 1.0);
    ${DEVELOPED}
}`;

/** A material of its own shader, for meshes that light themselves. */
const glowing = (fragmentShader) => (uniforms, options) => new THREE.ShaderMaterial({ uniforms, vertexShader: PLACED, fragmentShader, ...options });

export const paneMaterial = glowing(PANES);
export const roomMaterial = glowing(TODAYS_ROOM);
export const farMaterial = glowing(FAR_BLOCKS);
