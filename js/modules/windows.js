// The other works as windows (windows.css): each comes on when the page
// reaches it, and its film runs only while it is in view.

import { prefersReducedMotion } from './viewport.js';

// How much of a window has to show before somebody is home.
const SHOWN = 0.35;

export function initWindows() {
    const section = document.querySelector('.windows');
    if (!section || prefersReducedMotion()) return;
    section.classList.add('is-live');

    const watch = new IntersectionObserver((entries) => {
        for (const { target, isIntersecting } of entries) {
            const film = target.querySelector('video');
            if (!isIntersecting) {
                film.pause();
                continue;
            }
            target.closest('.window').classList.add('is-lit');
            // Turned down where films may not start by themselves; the still stays.
            film.play().catch(() => {});
        }
    }, { threshold: SHOWN });

    section.querySelectorAll('.window__pane').forEach((pane) => {
        pane.querySelector('video').addEventListener('playing', ({ target }) => target.classList.add('is-running'), { once: true });
        watch.observe(pane);
    });
}
