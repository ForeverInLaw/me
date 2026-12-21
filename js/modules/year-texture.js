// The year of contributions laid out as the block of flats has it: a column a
// week, Sunday on the top floor, the way GitHub draws it.

import { levelFor, levelThresholds } from './levels.js';

export const FLOORS = 7;

/**
 * `counts` per day, the first of them falling on `weekday` (0 is Sunday), as
 * RGBA texels, a row per weekday: red is the day's level (0..4 over 0..255),
 * green marks the loudest day. `today` is the last day's week and its floor,
 * counted from the ground.
 */
export function yearTexture(counts, weekday) {
    const weeks = Math.ceil((weekday + counts.length) / FLOORS);
    const texels = new Uint8Array(weeks * FLOORS * 4);
    const thresholds = levelThresholds(counts);
    const loudest = counts.indexOf(Math.max(...counts));

    counts.forEach((count, i) => {
        const slot = weekday + i;
        const at = ((slot % FLOORS) * weeks + Math.floor(slot / FLOORS)) * 4;
        texels[at] = Math.round(levelFor(count, thresholds) * 63.75);
        texels[at + 1] = i === loudest && count > 0 ? 255 : 0;
    });

    const last = weekday + counts.length - 1;
    return { weeks, texels, today: { week: Math.floor(last / FLOORS), floor: FLOORS - 1 - (last % FLOORS) } };
}

/** The index in `counts` of the window at `week` and `floor`, or -1 for one with no day of its own. */
export function dayOfWindow(week, floor, weekday, days) {
    if (floor < 0 || floor >= FLOORS) return -1;
    const i = week * FLOORS + (FLOORS - 1 - floor) - weekday;
    return i >= 0 && i < days ? i : -1;
}
