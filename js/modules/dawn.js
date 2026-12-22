/* global gsap, ScrollTrigger -- loaded as a classic script before the modules (index.html). */
// The end of the page is the end of the night: the same block seen square on
// from across the yard, its lights going out as the sky comes up. It is drawn
// by the opening scene's own block and copied here: they are never both in view.

import { prefersReducedMotion } from './viewport.js';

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

/** `opened` is the opening scene's promise of its block (hero.js). */
export async function initDawn(opened) {
    const section = document.querySelector('.dawn');
    const canvas = section?.querySelector('.dawn__block');
    if (!canvas) return;
    const stands = await opened;
    if (!stands) return;
    const { block, today } = stands;

    const state = { dawn: prefersReducedMotion() ? 1 : 0 };
    let near = false;
    const draw = () => {
        section.style.setProperty('--dawn', state.dawn.toFixed(3));
        if (near) block.draw({ ...yardView(today, canvas.clientWidth / canvas.clientHeight), lit: 99, dawn: state.dawn }, canvas);
    };
    new IntersectionObserver(([entry]) => {
        near = entry.isIntersecting;
        if (near) draw();
    }, { rootMargin: '30% 0px' }).observe(section);
    new ResizeObserver(draw).observe(canvas);
    if (state.dawn) return;

    gsap.to(state, {
        dawn: 1,
        ease: 'none',
        onUpdate: draw,
        scrollTrigger: { trigger: section, start: 'top 75%', end: 'bottom bottom', scrub: 0.6 },
    });
}
