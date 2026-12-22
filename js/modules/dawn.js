/* global gsap -- loaded as a classic script before the modules (index.html). */
// The end of the page is the end of the night: the desk again in the morning,
// getting light as it scrolls up (--dawn, dawn.css).

import { prefersReducedMotion } from './viewport.js';

export function initDawn() {
    const section = document.querySelector('.dawn');
    if (!section || prefersReducedMotion()) return;
    gsap.fromTo(section, { '--dawn': 0 }, {
        '--dawn': 1,
        ease: 'none',
        scrollTrigger: { trigger: section, start: 'top 75%', end: 'bottom bottom', scrub: 0.6 },
    });
}
