/* global gsap, ScrollTrigger -- loaded as a classic script before the modules (index.html). */
// "Selected works" as two floors of one wall, a project to a window. With room
// for it, scrolling walks along them: right along the first, down, and back
// left along the second, coming to rest where a window, or a pair of them,
// stands in the middle of the screen. A light goes on as its window comes into
// view. On a small screen, or with motion reduced, the floors are a plain
// column (floors.css) and only the lights are left.

import { prefersReducedMotion } from './viewport.js';
import { gather, planWalk, restAfter } from './walk-plan.js';

// Kept in step with the same query in floors.css.
const WALK_QUERY = '(min-width: 900px) and (min-height: 560px) and (prefers-reduced-motion: no-preference)';
const SCRUB_LAG = 0.6;
// Windows that fit into this much of the screen's width share a stop.
const TOGETHER = 0.97;
const REST = { delay: 0.12, duration: { min: 0.35, max: 0.9 }, ease: 'power2.inOut' };
// How much of a window has to be on screen, and how near its floor, for its
// light to go on, and to stay on: apart, so that no spot on the way flickers.
const TO_LIGHT = { share: 0.5, climb: 0.45 };
const TO_STAY = { share: 0.3, climb: 0.55 };

const { clamp } = gsap.utils;
const titleOf = (flat) => flat.querySelector('h3').textContent;

/**
 * The little elevation in the corner: a pane per project, and under them the
 * names of the lit ones, or of the one pointed at. Returns `light(flags)`.
 */
function drawPlan(plan, floors, jump) {
    const flats = floors.flat();
    const name = Object.assign(document.createElement('p'), { className: 'plan__name' });
    let lit = '';
    const panes = flats.map((flat) => {
        const pane = Object.assign(document.createElement('button'), { type: 'button', className: 'plan__pane', tabIndex: -1 });
        pane.style.setProperty('--light', flat.style.getPropertyValue('--light'));
        pane.addEventListener('click', () => jump(flat));
        pane.addEventListener('pointerenter', () => { name.textContent = titleOf(flat); });
        pane.addEventListener('pointerleave', () => { name.textContent = lit; });
        return pane;
    });
    const rows = floors.map((row) => {
        const floor = Object.assign(document.createElement('div'), { className: 'plan__floor' });
        floor.append(...row.map((flat) => panes[flats.indexOf(flat)]));
        return floor;
    });
    plan.replaceChildren(...rows, name);
    return (flags) => {
        panes.forEach((pane, i) => pane.classList.toggle('is-lit', flags[i]));
        const names = flats.filter((_, i) => flags[i]).map(titleOf).join(', ');
        if (names === lit) return;
        lit = names;
        name.textContent = names;
    };
}

function walk(section) {
    const path = section.querySelector('.works__walk');
    const stage = section.querySelector('.works__stage');
    const wall = section.querySelector('.works__wall');
    const floors = Array.from(section.querySelectorAll('.floor'));
    const rows = floors.map((floor) => Array.from(floor.querySelectorAll('.flat')));
    const flats = rows.flat();
    const state = { distance: 0 };
    let way;
    let stops;
    let places;

    const jump = (flat) => {
        const { rest } = places[flats.indexOf(flat)];
        window.scrollTo({ top: path.offsetTop + section.offsetTop + rest, behavior: 'smooth' });
    };
    const lightPlan = drawPlan(section.querySelector('.plan'), rows, jump);

    // Walked sideways, a window comes up faster than a lazy picture loads: they
    // are all sent for while the wall is still a screen away.
    const fetcher = new IntersectionObserver(([entry]) => {
        if (!entry.isIntersecting) return;
        wall.querySelectorAll('img').forEach((image) => { image.loading = 'eager'; });
        fetcher.disconnect();
    }, { rootMargin: '100% 0px' });
    fetcher.observe(section);

    // Everything is measured here, once; walking only writes.
    const measure = () => {
        const { clientWidth: vw, clientHeight: vh } = stage;
        const boxes = rows.map((row) => row.map((flat) => ({ left: flat.offsetLeft, right: flat.offsetLeft + flat.offsetWidth })));
        const middles = boxes.map((row) => gather(row, vw * TOGETHER));
        // The walk starts at the heading, which has the first screen to itself.
        way = planWalk(middles.map((row, floor) => ({ from: floor ? row[0] : vw / 2, to: row.at(-1) })), vw, vh);
        floors.forEach((floor, i) => { floor.style.left = `${way.lefts[i]}px`; });
        const rests = middles.map((row, floor) => row.map((middle) => way.distanceTo(floor, way.lefts[floor] + middle)));
        stops = [0, ...rests.flat()];
        places = boxes.flatMap((row, floor) => row.map(({ left, right }) => {
            const middle = way.lefts[floor] + (left + right) / 2;
            const near = way.distanceTo(floor, middle);
            const rest = rests[floor].reduce((best, stop) => (Math.abs(stop - near) < Math.abs(best - near) ? stop : best));
            return { left: way.lefts[floor] + left, width: right - left, middle, top: floor * vh, rest };
        }));
        path.style.height = `${way.length + vh}px`;
        return { vw, vh };
    };

    let size = measure();
    const place = () => {
        const { x, y } = way.at(state.distance);
        wall.style.transform = `translate3d(${-x}px, ${-y}px, 0)`;
        lightPlan(flats.map((flat, i) => {
            const { left, width, middle, top } = places[i];
            const across = Math.min(left + width, x + size.vw) - Math.max(left, x);
            const { share, climb } = flat.classList.contains('is-lit') ? TO_STAY : TO_LIGHT;
            const lit = across > Math.min(width, size.vw) * share && Math.abs(top - y) < size.vh * climb;
            flat.classList.toggle('is-lit', lit);
            if (across > 0) flat.style.setProperty('--look', clamp(-1, 1, (x + size.vw / 2 - middle) / size.vw * 1.6).toFixed(3));
            return lit;
        }));
    };

    const tween = gsap.to(state, {
        distance: () => way.length,
        ease: 'none',
        onUpdate: place,
        scrollTrigger: {
            trigger: path,
            start: 'top top',
            end: () => `+=${way.length}`,
            scrub: SCRUB_LAG,
            snap: {
                ...REST,
                // restAfter() minds the direction, and a throw is let run out first.
                directional: false,
                inertia: false,
                snapTo: (progress, self) => restAfter(stops, progress * way.length, self.direction) / way.length,
            },
            invalidateOnRefresh: true,
            onRefreshInit: () => { size = measure(); },
            onRefresh: place,
        },
    });
    place();

    // A link reached by the keyboard is walked to: off screen, the browser
    // would scroll the stage itself instead. So is a window named in the index.
    const follow = (event) => {
        stage.scrollLeft = 0;
        stage.scrollTop = 0;
        const flat = event.target.closest('.flat');
        if (flat && event.target.matches(':focus-visible')) jump(flat);
    };
    const lookUp = (event) => {
        const flat = flats.find(({ id }) => event.target.closest('.index a')?.hash === `#${id}`);
        if (!flat) return;
        event.preventDefault();
        jump(flat);
    };
    stage.addEventListener('focusin', follow);
    stage.addEventListener('click', lookUp);

    return () => {
        stage.removeEventListener('focusin', follow);
        stage.removeEventListener('click', lookUp);
        fetcher.disconnect();
        tween.kill();
        wall.style.transform = '';
        path.style.height = '';
        floors.forEach((floor) => { floor.style.left = ''; });
    };
}

/** In a column each light goes on as its window scrolls up, and stays on. */
function lightInTurn(section) {
    const flats = section.querySelectorAll('.flat');
    if (prefersReducedMotion()) {
        flats.forEach((flat) => flat.classList.add('is-lit'));
        return () => {};
    }
    const watcher = new IntersectionObserver((entries) => {
        entries.forEach(({ target, isIntersecting }) => {
            if (!isIntersecting) return;
            target.classList.add('is-lit');
            watcher.unobserve(target);
        });
    }, { rootMargin: '0px 0px -30% 0px' });
    flats.forEach((flat) => watcher.observe(flat));
    return () => watcher.disconnect();
}

export function initFloors() {
    const section = document.querySelector('.works');
    if (!section) return;
    const media = gsap.matchMedia();
    media.add(WALK_QUERY, () => walk(section));
    media.add(`not all and ${WALK_QUERY}`, () => lightInTurn(section));
}
