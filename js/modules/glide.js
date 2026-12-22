// Takes the page to a place at a pace of our own: the smooth scrolling of the
// browsers is another in each, and too quick for a frame that opens to the
// whole screen. Whoever scrolls meanwhile, by whatever means, has the page.

import { clamp } from './scrolling.js';

const MS_PER_PIXEL = 1.3;
const SHORTEST_MS = 380;
const LONGEST_MS = 780;
// A browser rounds what it is told to; more than this is somebody else.
const ROUNDED = 2;

const easeInOut = (share) => (share < 0.5 ? 2 * share ** 2 : 1 - (2 - 2 * share) ** 2 / 2);

/** `onBroken` hears when a glide has been given up half way. */
export function createGlide(onBroken) {
    let frame = 0;
    const stop = () => {
        if (!frame) return;
        cancelAnimationFrame(frame);
        frame = 0;
        onBroken();
    };
    ['wheel', 'touchmove', 'keydown'].forEach((type) => window.addEventListener(type, stop, { passive: true }));

    const go = (to) => {
        const from = window.scrollY;
        const lasts = clamp(Math.abs(to - from) * MS_PER_PIXEL, SHORTEST_MS, LONGEST_MS);
        const began = performance.now();
        let set = from;
        const step = (now) => {
            if (Math.abs(window.scrollY - set) > ROUNDED) {
                stop();
                return;
            }
            const share = clamp((now - began) / lasts);
            set = from + (to - from) * easeInOut(share);
            window.scrollTo({ top: set, behavior: 'instant' });
            frame = share < 1 ? requestAnimationFrame(step) : 0;
        };
        frame = requestAnimationFrame(step);
    };
    return { go, isGoing: () => frame !== 0 };
}
