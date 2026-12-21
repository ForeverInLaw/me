// The block of flats, drawn by one fragment shader on one triangle. The facade
// is the plane z = 0: a column per week of the year, a floor per weekday, one
// unit each, so every window is a day. The rooms behind the windows are not
// geometry: each ray that goes through a window is carried on to the walls of
// a box behind it ("interior mapping"), which is what gives them depth as the
// camera moves.

export const VERTEX = `#version 300 es
in vec2 position;
void main() {
    gl_Position = vec4(position, 0.0, 1.0);
}`;

// The wall itself, on its own so that the wall of the works can be printed from
// the same source (scripts/wall.mjs).
export const MASONRY = `
const float TILES = 20.0;  // to a panel, each way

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

// What only shows from close by: no two tiles are of one batch, each is worn
// and pitted, its upper edge catches the sky, and here and there one has come off.
float relief(vec2 p, vec2 tile) {
    vec2 id = floor(p * TILES);
    float batch = hash(id + 31.0);
    vec2 up = vec2(0.0015, 0.004);
    float pits = noise(p * 95.0) * 0.6 + noise(p * 210.0) * 0.4;
    float above = noise((p + up) * 95.0) * 0.6 + noise((p + up) * 210.0) * 0.4;
    float gone = step(0.985, batch) * step(max(abs(tile.x), abs(tile.y)), 0.44 + 0.06 * pits);
    float edge = smoothstep(0.34, 0.42, tile.y) - smoothstep(-0.34, -0.42, tile.y);
    return 0.10 * (batch - 0.5) + 0.34 * (pits - above) + 0.07 * edge * (1.0 - gone) - gone * (0.20 + 0.10 * pits);
}

// The bare wall at p, in panels, a pixel being foot of a panel wide.
float masonry(vec2 p, float foot) {
    float tone = 0.89 + 0.30 * (fbm(p * 3.0) - 0.5);
    // Rain runs down from the sills.
    tone -= 0.16 * smoothstep(0.45, 0.85, noise(vec2(p.x * 16.0, p.y * 1.4)));
    float near = 1.0 - smoothstep(0.004, 0.02, foot);
    vec2 tile = fract(p * TILES) - 0.5;
    tone -= 0.09 * near * smoothstep(0.42, 0.48, max(abs(tile.x), abs(tile.y)));
    float close = 1.0 - smoothstep(0.003, 0.009, foot);
    if (close > 0.0) tone += close * relief(p, tile);
    return tone;
}
`;

export const FRAGMENT = `#version 300 es
precision highp float;
precision highp int;

uniform vec2 uRes;
uniform vec3 uCam;
uniform mat3 uLook;
uniform float uFocal;
uniform float uShift;      // slides the picture up the lens, verticals kept upright
uniform sampler2D uDays;   // a texel per day: r = level 0..4, g = the year's loudest day
uniform float uWeeks;
uniform float uLit;        // how many weeks have their lights on, from the left
uniform vec2 uToday;       // today's window: week, floor
uniform vec3 uHover;       // the window under the pointer: week, floor, strength
uniform sampler2D uCover;  // what is playing, on the wall of today's room
uniform float uCoverOn;
uniform float uDawn;       // 0 night, 1 morning
out vec4 fragColor;

const float FLOORS = 7.0;
const float GROUND = -0.55;
const float ROOF = 7.32;
const float SPARE = 14.0;  // dark weeks past today: the ones not lived yet
const float DEPTH = 0.9;

// Today's room is larger than the window lets on, since the camera ends up in it.
const vec3 TODAY_LO = vec3(-1.3, -0.35, -1.7);
const vec3 TODAY_HI = vec3(2.3, 1.35, 0.0);
const vec2 POSTER = vec2(0.5, 0.52);
const float POSTER_HALF = 0.25;

const vec3 TUNGSTEN = vec3(1.0, 0.50, 0.16);
const vec3 WARM = vec3(1.0, 0.66, 0.33);
const vec3 TUBE = vec3(0.62, 0.92, 0.84);
const vec3 TELLY = vec3(0.30, 0.48, 1.0);
const vec3 PHYTO = vec3(1.0, 0.16, 0.66);

${MASONRY}
// 1 inside a..b, with edges as soft as the footprint of the pixel.
float band(float x, float a, float b, float w) {
    return clamp((x - a) / w + 0.5, 0.0, 1.0) * clamp((b - x) / w + 0.5, 0.0, 1.0);
}

float box(vec2 p, vec4 r, vec2 w) {
    return band(p.x, r.x, r.z, w.x) * band(p.y, r.y, r.w, w.y);
}

bool isToday(vec2 cell) {
    return distance(cell, uToday) < 0.5;
}

// Sampled rather than fetched: behind an early return, D3D compilers read
// texelFetch() as zero.
vec2 dayAt(vec2 cell) {
    vec2 at = vec2(cell.x + 0.5, FLOORS - 0.5 - cell.y) / vec2(uWeeks, FLOORS);
    vec2 inside = step(vec2(0), at) * step(at, vec2(1));
    return texture(uDays, at).rg * vec2(4.0, 1.0) * inside.x * inside.y;
}

// Every fourth stack of flats has loggias: a wide opening over a solid front.
bool isLoggia(float column) {
    return mod(column, 4.0) == 1.0 && column != uToday.x;
}

vec4 openingOf(float column) {
    return isLoggia(column) ? vec4(0.07, 0.40, 0.93, 0.90) : vec4(0.19, 0.24, 0.81, 0.82);
}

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

// The air by height above the horizon; the page's own sky (hero.css) sits
// behind the canvas and meets this at the horizon.
vec3 haze() {
    return mix(vec3(0.040, 0.082, 0.200), vec3(0.72, 0.52, 0.44), uDawn);
}

vec3 ambient() {
    return mix(vec3(0.020, 0.040, 0.105), vec3(0.42, 0.40, 0.46), uDawn);
}

/** Where a ray from inside a box leaves it. */
vec3 leaveBox(vec3 o, vec3 d, vec3 lo, vec3 hi, out vec3 normal) {
    vec3 t3 = (mix(lo, hi, step(0.0, d)) - o) / d;
    float t = min(t3.x, min(t3.y, t3.z));
    normal = -sign(d) * step(t3, vec3(t + 1e-5));
    return o + d * t;
}

vec3 flat_(vec2 cell, vec3 o, vec3 d, vec4 opening) {
    float power = powerOf(cell);
    vec3 lamp = lampOf(cell);
    float h = hash(cell + 1.7), h2 = hash(cell + 5.9), h3 = hash(cell + 8.2);
    vec3 n;
    vec3 p = leaveBox(o, d, vec3(0.03, 0.03, -DEPTH), vec3(0.97, 0.97, 0.0), n);

    vec3 bulb = vec3(0.5, 0.86, -DEPTH * 0.5);
    vec3 to = bulb - p;
    float light = (0.35 + 0.65 * max(dot(n, normalize(to)), 0.0)) / (0.55 + 5.0 * dot(to, to));
    vec3 paper = mix(vec3(0.75, 0.62, 0.48), vec3(0.50, 0.62, 0.60), h2);
    if (n.y > 0.5) paper *= 0.45;
    // A wardrobe against the back wall, in some.
    if (n.z > 0.5) {
        float side = h3 < 0.5 ? 0.06 : 0.60;
        paper *= 1.0 - 0.72 * step(h, 0.7) * box(p.xy, vec4(side, 0.03, side + 0.32, 0.50 + h2 * 0.2), vec2(0.012));
        paper *= 1.0 - 0.5 * step(0.6, h) * box(p.xy, vec4(0.42, 0.52, 0.62, 0.70), vec2(0.012));
    }
    vec3 col = paper * lamp * light * 2.6;
    col += lamp * 2.2 * smoothstep(0.10, 0.04, distance(p.xz, bulb.xz)) * step(0.5, -n.y);

    // Curtains hang just inside the glass, drawn as far as whoever lives there likes.
    vec2 g = o.xy + d.xy * (0.05 / max(-d.z, 0.05));
    float drawn = h2 < 0.22 ? 0.5 : 0.04 + 0.16 * h;
    float fromSide = min(g.x - opening.x, opening.z - g.x) / (opening.z - opening.x);
    float cloth = smoothstep(drawn + 0.01, drawn - 0.01, fromSide);
    float folds = 0.72 + 0.28 * sin(g.x * 85.0 + sin(g.y * 5.0) * 0.8);
    vec3 fabric = mix(vec3(0.95, 0.80, 0.62), vec3(0.78, 0.38, 0.30), step(0.72, h3));
    col = mix(col, fabric * lamp * folds * (0.45 + 0.35 * g.y), cloth * 0.92);
    return col * power * 1.55;
}

vec3 todaysRoom(vec3 o, vec3 d) {
    vec3 n;
    vec3 p = leaveBox(o, d, TODAY_LO, TODAY_HI, n);
    // The cover's own colour, taken from it blurred to nothing, and pushed.
    vec3 mean = textureLod(uCover, vec2(0.5, 0.35), 5.0).rgb;
    float grey = dot(mean, vec3(0.333));
    mean = max(mix(vec3(grey), mean, 2.4), 0.0) / max(grey, 0.08);
    vec3 tint = mix(TUNGSTEN, mean * vec3(0.80, 0.86, 1.05), uCoverOn);

    // The poster lights the room: a strip of light behind it, thrown on the wall.
    vec3 from = vec3(POSTER, TODAY_LO.z + 0.12) - p;
    float glow = 1.0 / (1.0 + 7.0 * dot(from, from));
    vec3 paint = n.y > 0.5 ? vec3(0.32, 0.27, 0.25) : vec3(0.52, 0.52, 0.58);
    vec3 col = paint * (tint * glow * glow * 0.46 + vec3(0.010, 0.018, 0.050));
    // The corners of the room, where the light has trouble getting.
    vec3 edge = min(p - TODAY_LO, TODAY_HI - p) + step(vec3(0.5), abs(n)) * 9.0;
    col *= 0.45 + 0.55 * smoothstep(0.0, 0.55, min(edge.x, min(edge.y, edge.z)));

    if (n.z > 0.5) {
        vec2 q = (p.xy - POSTER) / POSTER_HALF;
        float rim = max(abs(q.x), abs(q.y));
        col += tint * 0.55 * exp(-7.0 * max(rim - 1.0, 0.0));
        if (rim < 1.0) {
            vec3 art = pow(texture(uCover, vec2(q.x, -q.y) * 0.5 + 0.5).rgb, vec3(2.2));
            col = mix(TUNGSTEN * 0.9, art, uCoverOn);
        }
    }
    return col * smoothstep(0.0, 1.0, uLit - uToday.x) * (1.0 - 0.6 * uDawn);
}

// What the windows around throw on the wall at p.
vec3 spill(vec2 p, vec2 cell) {
    vec3 sum = vec3(0);
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        vec2 c = cell + vec2(x, y);
        float power = powerOf(c);
        if (power <= 0.0) continue;
        vec4 r = openingOf(c.x);
        vec2 q = p - c;
        float away = length(max(max(r.xy - q, q - r.zw), 0.0));
        sum += lampOf(c) * power * exp(-away * 9.0);
    }
    return sum;
}

vec3 concrete(vec2 p, vec2 cell, vec2 w) {
    float foot = max(w.x, w.y);
    float tone = masonry(p, foot) + 0.18 * (hash(cell + 21.0) - 0.5);
    // The seams between panels, tarred over by hand.
    vec2 seam = min(fract(p), 1.0 - fract(p));
    float tar = 0.008 + 0.014 * noise(p * 9.0) + (1.0 - smoothstep(0.003, 0.009, foot)) * 0.005 * (noise(p * 45.0) - 0.5);
    tone *= 1.0 - 0.62 * max(band(seam.x, -1.0, tar, w.x), band(seam.y, -1.0, tar, w.y));
    return vec3(0.60, 0.62, 0.66) * max(tone, 0.05);
}

vec3 facade(vec3 o, vec3 d, float t, float pixel) {
    vec3 hit = o + d * t;
    vec2 p = hit.xy;
    vec2 cell = floor(p);
    vec2 f = p - cell;
    vec2 w = max(vec2(pixel * t / max(-d.z, 0.04), pixel * t * 1.1), 1e-4);

    vec3 street = vec3(1.0, 0.46, 0.14) * 0.20 * exp(-max(p.y - GROUND, 0.0) * 0.75) * (0.6 + 0.4 * sin(p.x * 0.9));
    vec3 light = ambient() * (0.55 + 0.45 * p.y / FLOORS) + street * (1.0 - uDawn);
    vec3 wall = concrete(p, cell, w);
    vec3 thrown = spill(p, cell);
    vec3 col = wall * light;

    bool home = p.y >= 0.0 && p.y < FLOORS;
    if (!home) {
        // The parapet above the top floor and the plinth under the first.
        col *= p.y < 0.0 ? 0.62 : 0.80;
        return col + wall * thrown * 0.16;
    }
    col += wall * thrown * 0.26;

    vec4 r = openingOf(cell.x);
    bool loggia = isLoggia(cell.x);
    if (loggia) {
        vec3 painted = mix(vec3(0.24, 0.38, 0.46), vec3(0.52, 0.42, 0.26), step(0.55, hash(vec2(cell.x, 4.0))));
        float front = box(f, vec4(0.05, 0.06, 0.95, 0.385), w);
        float ribs = 0.86 + 0.14 * smoothstep(0.3, 0.5, abs(fract(f.x * 14.0) - 0.5)) * (1.0 - smoothstep(0.01, 0.05, w.x));
        col = mix(col, painted * ribs * (light * 1.1 + thrown * 0.25), front);
    }

    float glass = box(f, r, w);
    if (glass > 0.0) {
        vec3 inside = isToday(cell) ? todaysRoom(vec3(f, 0.0), d) : flat_(cell, vec3(f, 0.0), d, r);
        // An unlit pane shows the sky it faces.
        float unlit = 1.0 - clamp(powerOf(cell) * 3.0, 0.0, 1.0);
        float up = clamp(0.35 + d.y * 1.2 + f.y * 0.25, 0.0, 1.0);
        inside += mix(vec3(0.010, 0.018, 0.040), ambient() * 1.15, up) * (0.12 + 0.60 * unlit) * (isToday(cell) ? 0.0 : 1.0);

        // Frame and mullions; today's window stands open.
        vec2 span = r.zw - r.xy;
        float split = r.x + span.x * (loggia ? 0.5 : hash(cell + 2.0) < 0.5 ? 0.36 : 0.64);
        float bars = 1.0 - box(f, r + vec4(0.018, 0.018, -0.018, -0.018), w);
        if (!isToday(cell)) {
            bars = max(bars, band(f.x, split - 0.011, split + 0.011, w.x));
            if (loggia) bars = max(bars, max(band(f.x, r.x + span.x * 0.25 - 0.008, r.x + span.x * 0.25 + 0.008, w.x), band(f.x, r.x + span.x * 0.75 - 0.008, r.x + span.x * 0.75 + 0.008, w.x)));
        }
        vec3 wood = vec3(0.72, 0.74, 0.78) * light * 1.1 + lampOf(cell) * powerOf(cell) * 0.10;
        col = mix(col, mix(inside, wood, bars), glass);
    }
    // The sill catches the light of the room above it.
    float sill = box(f, vec4(r.x - 0.025, r.y - 0.035, r.z + 0.025, r.y - 0.006), w);
    return mix(col, vec3(0.70, 0.72, 0.76) * (light + lampOf(cell) * powerOf(cell) * 0.35), sill * (loggia ? 0.0 : 1.0));
}

// Other blocks along the horizon, too far to have days of their own.
vec4 skyline(vec3 d) {
    float across = atan(d.x, -d.z) * 9.0;
    float up = d.y / length(d.xz);
    vec4 sum = vec4(0);
    for (int i = 0; i < 2; i++) {
        float k = 1.0 + float(i) * 0.8;
        float at = across * k + float(i) * 17.0;
        float id = floor(at);
        float tall = (0.030 + 0.060 * hash(vec2(id, float(i)))) / k;
        if (up < tall && up > -0.02) {
            vec2 g = vec2(fract(at) * 16.0, up * 260.0);
            float lit = step(0.80, hash(floor(g) + id)) * step(0.3, fract(g.x)) * step(0.4, fract(g.y)) * (1.0 - uDawn);
            sum = vec4(haze() * (0.50 + 0.22 * float(i)) + TUNGSTEN * lit * 0.07, 1.0);
        }
    }
    return sum;
}

// How much of the pixel the block covers where the ray meets its wall at p: the
// outline is as soft as the pixel's own footprint there, however slanted.
float coverage(vec2 p, vec3 ray) {
    vec2 perX = (uLook[0].xy * ray.z - ray.xy * uLook[0].z) / (ray.z * ray.z);
    vec2 perY = (uLook[1].xy * ray.z - ray.xy * uLook[1].z) / (ray.z * ray.z);
    vec2 w = max(sqrt(perX * perX + perY * perY) * uCam.z * 2.0 / uRes.y, 1e-5);
    return band(p.x, 0.0, uWeeks + SPARE, w.x) * band(p.y, GROUND - 1.0, ROOF, w.y);
}

// A shoulder on the highlights, so a bright room keeps its colour.
vec3 develop(vec3 col) {
    return pow(1.0 - exp(-col * 1.55), vec3(1.0 / 2.2));
}

void main() {
    vec2 q = (2.0 * gl_FragCoord.xy - uRes) / uRes.y;
    q.y += uShift;
    vec3 ray = uLook * vec3(q, -uFocal);
    vec3 d = normalize(ray);
    float pixel = 2.0 / (uRes.y * uFocal);
    vec3 col = vec3(0);
    // What stands behind the block, and how much of the pixel is the block's.
    vec4 behind = vec4(0);
    float cover = 1.0;

    if (uCam.z < 0.0) {
        col = todaysRoom(uCam - vec3(uToday, 0.0), d);
    } else {
        vec3 o = uCam;
        float walked = 0.0;
        float wet = 0.0;
        float toWall = d.z < 0.0 ? -o.z / d.z : 1e6;
        float toGround = d.y < 0.0 ? (GROUND - o.y) / d.y : 1e6;
        if (toGround < toWall) {
            // Wet asphalt: the ray goes on, up off the ground, shaken by the puddles.
            o += d * toGround;
            walked = toGround;
            float rough = fbm(o.xz * vec2(1.6, 2.6));
            d.x += (noise(o.xz * 9.0) - 0.5) * 0.05;
            d.y = -d.y + (rough - 0.5) * 0.10 + 0.02;
            d = normalize(d);
            wet = 0.14 + 0.46 * smoothstep(0.40, 0.66, rough);
            toWall = d.z < 0.0 ? -o.z / d.z : 1e6;
        }
        vec3 p = o + d * toWall;
        bool built = toWall < 1e5 && p.y > GROUND && p.y < ROOF && p.x > 0.0 && p.x < uWeeks + SPARE;
        if (wet == 0.0) {
            cover = toWall < 1e5 ? coverage(p.xy, ray) : 0.0;
            built = cover > 0.0;
            if (cover < 1.0) behind = skyline(d);
        }
        float far = walked + toWall;
        if (built) {
            col = facade(o, d, toWall, pixel * (1.0 + walked / max(toWall, 0.1)) * (wet > 0.0 ? 2.5 : 1.0));
            col = mix(haze(), col, exp(-max(far - 14.0, 0.0) * 0.0075));
        } else if (wet > 0.0) {
            col = haze() * 0.8;
        }
        if (wet > 0.0) {
            vec3 asphalt = ambient() * 0.16 + vec3(1.0, 0.5, 0.2) * 0.012 * (1.0 - uDawn);
            col = mix(haze() * 0.62, asphalt + col * wet, exp(-walked * 0.022));
        }
    }

    float grain = (hash(gl_FragCoord.xy) - 0.5) / 255.0 * 2.0;
    vec4 front = vec4(clamp(develop(col) + grain, 0.0, 1.0), 1.0) * cover;
    vec4 back = vec4(clamp(develop(behind.rgb) + grain, 0.0, 1.0), 1.0) * behind.a;
    fragColor = front + back * (1.0 - cover);
}`;

// What the scene (hero.js) has to know of the geometry above to put the camera
// in front of the poster.
export const GEOMETRY = {
    floors: 7,
    spareWeeks: 14,
    wallZ: -1.7,
    poster: { x: 0.5, y: 0.52, size: 0.5 },
};
