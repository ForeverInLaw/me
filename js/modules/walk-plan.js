// The route past the works (floors.js): plain sums, no page needed.

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

/**
 * The way along floors `widths` wide on a screen `vw` by `vh`: where each floor
 * starts, how long the walk is, and `at(distance)`, the wall's offset after
 * that much of it. Every other floor is walked backwards, so it hangs from the
 * edge the one above it ended on.
 */
export function planWalk(widths, vw, vh) {
    const legs = [];
    const lefts = [];
    let x = 0;
    let length = 0;
    widths.forEach((width, floor) => {
        const span = Math.max(0, width - vw);
        const forward = floor % 2 === 0;
        lefts.push(forward ? x : x - span);
        const to = forward ? x + span : x - span;
        legs.push({ from: length, span, x, to, y: floor * vh });
        length += span;
        x = to;
        if (floor < widths.length - 1) length += vh;
    });
    const at = (distance) => {
        const d = clamp(distance, 0, length);
        const floor = Math.max(0, legs.findLastIndex((leg) => d >= leg.from));
        const leg = legs[floor];
        const along = d - leg.from;
        if (along <= leg.span) return { x: leg.x + (leg.to - leg.x) * (leg.span ? along / leg.span : 0), y: leg.y };
        return { x: leg.to, y: leg.y + along - leg.span };
    };
    /** How far along the walk the wall's point `x` on `floor` is in the middle of the screen. */
    const distanceTo = (floor, px) => {
        const leg = legs[floor];
        const [from, to] = [leg.x, leg.to].sort((a, b) => a - b);
        return leg.from + Math.abs(clamp(px - vw / 2, from, to) - leg.x);
    };
    return { lefts, length, at, distanceTo };
}
