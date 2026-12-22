// The way round the page (.ways, ways.css). It lies over the desk and scrolls
// away with it, and comes back over the page as a bar for whoever turns back up.

import { clamp, onScroll } from './scrolling.js';

// By here it has scrolled out of sight, and can be taken for the bar unseen.
const GONE = 80;
// How far back up counts as turning back.
const TURN = 60;

export function initWays() {
    const ways = document.querySelector('.ways');
    if (!ways) return;
    let last = window.scrollY;
    let climbed = 0;
    let bar = false;
    onScroll(() => {
        // Without the bounce at either end of the page, which is no turning back.
        const y = clamp(window.scrollY, 0, document.documentElement.scrollHeight - window.innerHeight);
        climbed = y < last ? climbed + last - y : 0;
        last = y;
        if (y > GONE) bar = true;
        else if (y < 1) bar = false;
        const open = bar && climbed > TURN;
        ways.classList.toggle('is-bar', bar);
        ways.classList.toggle('is-open', open);
        // Only what has been open has anywhere to slide from.
        if (open || !bar) ways.classList.toggle('is-sliding', open);
    });
}
