// The camera in front of the block, and the same sums run backwards: which
// window a point of the screen is on. Units are the block's (block-measures.js):
// the facade is the plane z = 0, a window to a unit.

export const focalOf = (fov) => 1 / Math.tan((fov * Math.PI) / 360);

/** Column-major rotation for a camera turned left by `yaw` and up by `pitch` (radians). */
export function lookMatrix({ yaw, pitch }) {
    const [cy, sy, cp, sp] = [Math.cos(yaw), Math.sin(yaw), Math.cos(pitch), Math.sin(pitch)];
    return [cy, 0, -sy, sy * sp, cp, cy * sp, sy * cp, -sp, cy * cp];
}

/** The window under a point given in -1..1 across the screen's height, `null` off the facade. */
export function windowUnder(view, x, y) {
    const m = lookMatrix(view);
    const f = -focalOf(view.fov);
    const ray = [0, 1, 2].map((row) => m[row] * x + m[3 + row] * y + m[6 + row] * f);
    if (view.z <= 0 || ray[2] >= 0) return null;
    const t = -view.z / ray[2];
    return { week: Math.floor(view.x + ray[0] * t), floor: Math.floor(view.y + ray[1] * t) };
}

/**
 * Where the camera stands, looking straight on, for a square `size` units wide
 * at (x, y, z) to fill `rect` of a screen `width` by `height` pixels.
 */
export function standBefore({ x, y, z, size }, rect, { width, height, fov }) {
    const focal = (focalOf(fov) * height) / 2;
    const away = (size * focal) / rect.width;
    return {
        x: x - ((rect.left + rect.width / 2 - width / 2) / focal) * away,
        y: y + ((rect.top + rect.height / 2 - height / 2) / focal) * away,
        z: z + away,
        yaw: 0,
        pitch: 0,
    };
}
