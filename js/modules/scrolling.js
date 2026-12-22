// What the parts of the page that go by its scrolling have in common.

export const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));

/** How much of a box `height` tall, with its top at `top`, lies above `line`: 0..1. */
export const shareAbove = (top, height, line) => (height > 0 ? clamp((line - top) / height) : 0);

/** Calls `look` now, and again whenever the page moves or the window changes. */
export function onScroll(look) {
    window.addEventListener('scroll', look, { passive: true });
    window.addEventListener('resize', look);
    look();
}

let sent = false;

/** Says that the next move of the page is a link's or a key's, not the hand's. */
export const send = () => { sent = true; };

/** Whether the move just made was; asked once a move. */
export function wasSent() {
    const was = sent;
    sent = false;
    return was;
}

// Still for this long, the page counts as at rest. The browsers' own scrollend
// comes for some ways of scrolling and not for others.
const STILL_MS = 120;

/**
 * Calls `done` each time scrolling is over: the fling has run out and no finger
 * is down. Returns a function that asks for one more call, unless it goes on.
 */
export function onScrollEnd(done) {
    let touching = false;
    let still = 0;
    const wait = () => {
        clearTimeout(still);
        if (!touching) still = setTimeout(done, STILL_MS);
    };
    window.addEventListener('scroll', wait, { passive: true });
    // A finger may also stop a page and lift without having moved it.
    ['touchstart', 'touchend', 'touchcancel'].forEach((type) => window.addEventListener(type, ({ touches }) => {
        touching = touches.length > 0;
        wait();
    }, { passive: true }));
    return wait;
}
