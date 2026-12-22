// Following a link within the page. What is near is scrolled to. Further off,
// scrolling would flash every work on the way past, so the place opens to the
// whole screen out of the link itself, as the frames of the works do (links.css).
//
// The keyboard gets there at once, and so does everyone who asked for less motion.

import { createGlide } from './glide.js';
import { clamp, send } from './scrolling.js';
import { prefersReducedMotion } from './viewport.js';

// In screens.
const NEAR = 1.5;
// A picture not there by then comes up in its open frame.
const PATIENCE_MS = 500;

/** Where the page has to be for `target` to be shown, as the browser would have it. */
function placeOf(target) {
    const { scrollHeight, clientHeight } = document.documentElement;
    const top = target.getBoundingClientRect().top + window.scrollY - parseFloat(getComputedStyle(target).scrollMarginTop);
    return clamp(top, 0, scrollHeight - clientHeight);
}

/** Settles when the pictures of `target` can be shown, or patience is out. */
function pictures(target) {
    const loading = Array.from(target.querySelectorAll('img'), (img) => {
        img.loading = 'eager';
        return img.decode();
    });
    return Promise.race([
        Promise.allSettled(loading),
        new Promise((resolve) => { setTimeout(resolve, PATIENCE_MS); }),
    ]);
}

/** Opens the page at `target` to the whole screen out of the box `from`. */
function open(target, from) {
    const { clientWidth, clientHeight } = document.documentElement;
    const inset = [from.top, clientWidth - from.right, clientHeight - from.bottom, from.left];
    document.documentElement.style.setProperty('--opens-from', inset.map((side) => `${Math.max(0, side).toFixed(1)}px`).join(' '));
    const opening = document.startViewTransition(() => {
        send();
        window.scrollTo({ top: placeOf(target), behavior: 'instant' });
    });
    // Whoever scrolls on does not wait for the rest of it.
    const over = new AbortController();
    ['wheel', 'touchmove', 'keydown'].forEach((type) => window.addEventListener(type, () => opening.skipTransition(), { passive: true, signal: over.signal }));
    // Nor does whoever clicks: the page takes no clicks until it is over, so
    // this one is made again on what turns out to be there.
    window.addEventListener('click', (event) => {
        if (event.target !== document.documentElement) return;
        const { clientX, clientY, detail } = event;
        opening.skipTransition();
        opening.finished.then(() => {
            const there = document.elementFromPoint(clientX, clientY);
            there?.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, clientX, clientY, detail }));
        });
    }, { signal: over.signal });
    opening.finished.finally(() => over.abort());
    // Skipped before it began, it still leads there.
    opening.ready.catch(() => {});
}

export function initLinks() {
    const glide = createGlide(() => {});
    let asked = 0;
    document.addEventListener('click', async (event) => {
        const link = event.target.closest('a[href^="#"]');
        const target = link && document.querySelector(link.hash);
        const byKeyboard = event.detail === 0;
        const elsewhere = event.ctrlKey || event.metaKey || event.shiftKey || event.altKey;
        if (!target || byKeyboard || elsewhere || prefersReducedMotion()) return;
        const near = Math.abs(placeOf(target) - window.scrollY) <= NEAR * window.innerHeight;
        if (!near && !document.startViewTransition) return;

        event.preventDefault();
        if (link.hash !== window.location.hash) window.history.pushState(null, '', link.hash);
        if (near) {
            glide.go(placeOf(target));
            return;
        }
        asked += 1;
        const turn = asked;
        const from = event.target.getBoundingClientRect();
        await pictures(target);
        if (turn === asked) open(target, from);
    });
}
