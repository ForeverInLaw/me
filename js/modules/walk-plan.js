// The route past the works (floors.js): plain sums, no page needed.

// Stopped sooner than this share of the way to the next stop, one stays put.
const SET_OFF = 0.15;

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

/**
 * Splits a row of windows, `{ left, right }` in the order they are walked past,
 * into the groups a screen `room` wide has the space to show at once, and gives
 * the middle of each.
 */
export function gather(windows, room) {
    const groups = [];
    windows.forEach(({ left, right }) => {
        const last = groups.at(-1);
        const wide = last && { left: Math.min(last.left, left), right: Math.max(last.right, right) };
        if (wide && wide.right - wide.left <= room) groups[groups.length - 1] = wide;
        else groups.push({ left, right });
    });
    return groups.map((group) => (group.left + group.right) / 2);
}

/**
 * The way along floors on a screen `vw` by `vh`, each walked with the middle of
 * the screen going `from` one point of it `to` another, either way. Gives where
 * each floor hangs so that it starts under the end of the one above, how long
 * the walk is, and `at(distance)`, the wall's offset after that much of it.
 */
export function planWalk(floors, vw, vh) {
    const legs = [];
    const lefts = [];
    let x = 0;
    let length = 0;
    floors.forEach(({ from, to }, floor) => {
        const span = Math.abs(to - from);
        lefts.push(x + vw / 2 - from);
        legs.push({ from: length, span, x, to: x + to - from, y: floor * vh });
        length += span;
        x += to - from;
        if (floor < floors.length - 1) length += vh;
    });
    const at = (distance) => {
        const d = clamp(distance, 0, length);
        const leg = legs.findLast((candidate) => d >= candidate.from);
        const along = d - leg.from;
        if (along <= leg.span) return { x: leg.x + (leg.to - leg.x) * (leg.span ? along / leg.span : 0), y: leg.y };
        return { x: leg.to, y: leg.y + along - leg.span };
    };
    /** How far along the walk the wall's point `x` on `floor` is in the middle of the screen. */
    const distanceTo = (floor, px) => {
        const leg = legs[floor];
        return leg.from + clamp((px - vw / 2 - leg.x) * Math.sign(leg.to - leg.x), 0, leg.span);
    };
    return { lefts, length, at, distanceTo };
}

/**
 * Where to come to rest having stopped at `distance` on the way in `direction`:
 * at the next of the `stops`, or right here if the last one is hardly left. It
 * never leads back, so it cannot fight the hand that scrolls.
 */
export function restAfter(stops, distance, direction) {
    const behind = stops.findLast((stop) => stop <= distance);
    const ahead = stops.find((stop) => stop >= distance);
    if (behind === undefined || ahead === undefined || behind === ahead) return distance;
    const [left, next] = direction < 0 ? [ahead, behind] : [behind, ahead];
    return Math.abs(distance - left) < Math.abs(next - left) * SET_OFF ? distance : next;
}
