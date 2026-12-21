/* global gsap, ScrollTrigger -- loaded as a classic script before the modules (index.html). */
// The end of the page is the end of the night: the same block seen square on
// from across the yard, its lights going out as the sky comes up.

import { createBlock } from './block.js';
import { loadGithub } from './github-data.js';
import { calendarDays } from './day-label.js';
import { prefersReducedMotion } from './viewport.js';
import { yearTexture } from './year-texture.js';

const FOV = 30;
// How many windows a screen this wide shows; a phone gets the latest weeks.
const WEEKS_ACROSS = { wide: 56, narrow: 17 };

/** The camera far enough back for the block to stand along the bottom of the canvas. */
function yardView(today, aspect) {
    const wide = aspect > 1;
    const across = wide ? WEEKS_ACROSS.wide : WEEKS_ACROSS.narrow;
    const z = across / 2 / (Math.tan((FOV * Math.PI) / 360) * aspect);
    return {
        x: wide ? 28 : today.week - 5.5,
        y: 2.4,
        z,
        yaw: 0,
        pitch: 0,
        fov: FOV,
        // Down to the foot of the canvas, with a strip of the yard before it.
        shift: 0.8,
    };
}

/** Resolves once `element` is within two screens of being seen. */
const nearing = (element) => new Promise((resolve) => {
    new IntersectionObserver(([entry], observer) => {
        if (!entry.isIntersecting) return;
        observer.disconnect();
        resolve();
    }, { rootMargin: '200% 0px' }).observe(element);
});

export async function initDawn() {
    const section = document.querySelector('.dawn');
    const canvas = section?.querySelector('.dawn__block');
    if (!canvas) return;
    // A second block is a second shader to build: not while the first is busy.
    await nearing(section);
    const block = await createBlock(canvas);
    if (!block) return;

    const { calendar } = await loadGithub();
    const year = yearTexture(calendar.counts, calendarDays(calendar.start)(0).getUTCDay());
    block.setYear(year);

    const state = { dawn: prefersReducedMotion() ? 1 : 0 };
    const draw = () => {
        section.style.setProperty('--dawn', state.dawn.toFixed(3));
        block.draw({ ...yardView(year.today, canvas.clientWidth / canvas.clientHeight), lit: 99, dawn: state.dawn });
    };
    new ResizeObserver(draw).observe(canvas);
    if (state.dawn) return;

    gsap.to(state, {
        dawn: 1,
        ease: 'none',
        onUpdate: draw,
        scrollTrigger: { trigger: section, start: 'top 75%', end: 'bottom bottom', scrub: 0.6 },
    });
}
