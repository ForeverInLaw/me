// The names of the other works come up one by one as the page reaches them
// (credits.css). Without the script, or with motion reduced, they just stand.

import { prefersReducedMotion } from './viewport.js';

export function initCredits() {
    const section = document.querySelector('.credits');
    if (!section || prefersReducedMotion()) return;
    section.classList.add('is-live');

    const watch = new IntersectionObserver((entries) => {
        for (const { target, isIntersecting } of entries) {
            if (!isIntersecting) continue;
            target.classList.add('is-up');
            watch.unobserve(target);
        }
    }, { threshold: 0.6 });
    section.querySelectorAll('.credit').forEach((credit) => watch.observe(credit));
}
