/* global gsap, ScrollTrigger -- loaded as a classic script before the modules (index.html). */
// The main works as scenes. Scrolling lifts the next one in as a small frame
// around its object and opens it to the whole screen; once open, the name comes
// up letter by letter behind the object, the words follow, and the frame stands
// for a while before the next. The first time a scene opens it also holds back
// a hard flick, so that its words are not scrolled past by accident.

import { prefersReducedMotion } from './viewport.js';
import { openFrame, settle } from './scene-plan.js';
import { isUpright, typeReady, widthPerPixel } from './type-fit.js';

// The pictures: their proportions, the box of the object in them (left, top,
// right, bottom), and for a wide screen how far into the object's width the
// name may run, how far down it hangs, and how far down the picture is moved.
const SETS = {
    redstone: { ratio: 1.5, box: [0.458, 0.169, 0.909, 0.87], reach: 1, hang: 0.05, drop: 0.09 },
    customerai: { ratio: 1.5, box: [0.382, 0.101, 0.933, 0.914], reach: 0.25, hang: 0.235 },
    g3: { ratio: 1.5, box: [0.395, 0.221, 0.97, 0.94], reach: 0.12, hang: 0.1 },
    mosh: { ratio: 1.5, box: [0.363, 0.101, 0.979, 0.921], reach: 0.4, hang: 0.1 },
    trellis: { ratio: 1.5, box: [0.44, 0.152, 0.943, 0.854], reach: -0.015, hang: 0.12 },
    balansear: { ratio: 1.5, box: [0.352, 0.069, 0.97, 0.86], reach: 0.5, hang: 0.07 },
    reed: { ratio: 1.5, box: [0.496, 0.111, 0.866, 0.968], reach: 0.14, hang: 0.1 },
};
// The tallest a name gets, in screens, and on an upright one.
const TALLEST = 0.62;
const TALLEST_UPRIGHT = 0.24;
// Capitals take this much of the font size, and that much of them goes behind.
const CAPITALS = 0.72;
const TUCKED = 0.14;
// How far down a name reaches, in font sizes: to its baseline, or with a tail.
const DEPTH = 0.92;
const DEPTH_WITH_TAIL = 1.12;
// The frame before it opens, in shares of the screen.
const SMALL = { width: 0.32, height: 0.46 };
const SMALL_UPRIGHT = { width: 0.68, height: 0.4 };
const ZOOM = 0.16;

// Open and shut apart, so that a trembling hand does not replay the name.
const OPEN_AT = 0.985;
const SHUT_AT = 0.5;
// How long a scene holds back the first scroll past it, and how lately a hand
// must have moved the page for it to be that and not a link.
const HOLD_MS = 1100;
const HAND_MS = 1200;
const REST = { delay: 0.08, duration: { min: 0.3, max: 0.8 }, ease: 'power2.inOut' };

const { clamp } = gsap.utils;
const px = (value) => `${value.toFixed(1)}px`;

function splitName(title) {
    const name = title.textContent;
    title.ariaLabel = name;
    title.replaceChildren(...Array.from(name, (letter, i) => {
        const span = Object.assign(document.createElement('span'), { textContent: letter, ariaHidden: 'true' });
        span.style.setProperty('--i', i);
        return span;
    }));
}

/** The object to the right, the name from the left edge to behind it. */
function setWide({ set, size, edge, perPixel, words, depth }) {
    const { width, height } = size;
    const [left, head, right, bottom] = set.box;
    const photo = { width: height * set.ratio, height, top: height * (set.drop ?? 0) };
    photo.left = width - photo.width;
    const top = height * set.hang;
    const end = Math.min(width - edge, photo.left + photo.width * (left + (right - left) * set.reach));
    return {
        photo,
        name: { size: Math.min((end - edge) / perPixel, height * TALLEST, (height - words - top) / depth), top },
        middle: { x: photo.left + photo.width * (left + right) / 2, y: photo.top + height * (head + bottom) / 2 },
    };
}

/** The object across the screen, the name over it, the words below. */
function setUpright({ set, size, edge, perPixel, words, head }) {
    const { width, height } = size;
    const [left, top, right, bottom] = set.box;
    const room = height - words - head;
    const nameSize = Math.min((width - 2 * edge) / perPixel, height * TALLEST_UPRIGHT);
    const above = nameSize * CAPITALS * (1 - TUCKED);
    const across = Math.max(width, (width * 0.92) / (right - left));
    const photo = { width: Math.min(across, ((room - above) * 0.94 * set.ratio) / (bottom - top)) };
    photo.height = photo.width / set.ratio;
    photo.left = clamp(Math.min(0, width - photo.width), Math.max(0, width - photo.width), width / 2 - photo.width * (left + right) / 2);
    const tall = photo.height * (bottom - top);
    const nameTop = head + Math.max(0, room - above - tall) / 2;
    photo.top = nameTop + above - photo.height * top;
    return {
        photo,
        name: { size: nameSize, top: nameTop },
        middle: { x: width / 2, y: photo.top + photo.height * (top + bottom) / 2 },
    };
}

export function initScenes() {
    const stack = document.querySelector('.scenes');
    if (!stack) return;
    const lead = stack.querySelector('.works__head');
    const live = !prefersReducedMotion();
    const scenes = Array.from(stack.querySelectorAll('.scene'), (el) => ({
        el,
        set: SETS[el.id],
        frame: el.querySelector('.scene__frame'),
        title: el.querySelector('h3'),
        about: el.querySelector('.scene__about'),
        seen: false,
        since: null,
    }));
    stack.classList.toggle('is-live', live);
    if (live) scenes.forEach(({ title }) => splitName(title));

    const lay = () => {
        const [{ frame }] = scenes;
        const upright = isUpright(frame);
        stack.classList.toggle('is-upright', upright);
        const size = { width: frame.clientWidth, height: frame.clientHeight };
        const edge = parseFloat(getComputedStyle(scenes[0].title).left);
        const measured = scenes.map(({ title, about }) => ({
            perPixel: widthPerPixel(title),
            depth: /[gjpqy]/.test(title.textContent) ? DEPTH_WITH_TAIL : DEPTH,
            words: size.height - about.offsetTop + 20,
        }));
        const start = stack.getBoundingClientRect().top + window.scrollY;
        lead.style.setProperty('--lift', px(Math.min(0, size.height - lead.offsetHeight)));
        scenes.forEach((scene, i) => {
            const given = { set: scene.set, size, edge, head: 76, ...measured[i] };
            const { photo, name, middle } = upright ? setUpright(given) : setWide(given);
            Object.entries({
                '--photo-left': px(photo.left),
                '--object-left': px(photo.width * scene.set.box[0]),
                '--photo-right': 'auto',
                '--photo-top': px(photo.top),
                '--photo-height': px(photo.height),
                // Narrower than the screen, it runs out to the sides as well.
                '--side': photo.width < size.width - 1 ? '14%' : '0%',
                '--name-size': px(name.size),
                '--name-top': px(name.top),
                '--middle': `${px(middle.x - photo.left)} ${px(middle.y - photo.top)}`,
            }).forEach(([key, value]) => scene.frame.style.setProperty(key, value));
            const share = upright ? SMALL_UPRIGHT : SMALL;
            const small = { width: size.width * share.width, height: size.height * share.height };
            small.left = clamp(edge, size.width - edge - small.width, middle.x - small.width / 2);
            small.top = clamp(size.height * 0.1, size.height * 0.94 - small.height, middle.y - small.height / 2);
            const from = scene.el.getBoundingClientRect().top + window.scrollY;
            Object.assign(scene, { small, from });
        });
        const opens = parseFloat(getComputedStyle(scenes[0].el).scrollMarginTop) * -1 - 2;
        scenes.forEach((scene, i) => {
            scene.held = scene.from + opens;
            scene.until = scenes[i + 1]?.from ?? stack.offsetHeight + start - size.height;
        });
        return { start, size, opens, spans: [{ from: start, to: scenes[0].from }, ...scenes.map(({ held, until }) => ({ from: held, to: until }))] };
    };

    let plan = lay();
    window.addEventListener('resize', () => { plan = lay(); if (live) draw(); });
    typeReady().then(() => { plan = lay(); if (live) draw(); });
    if (!live) return;

    function draw() {
        const y = window.scrollY;
        scenes.forEach(({ el, frame, small, from }, i) => {
            const share = clamp(0, 1, (y - from) / plan.opens);
            const { inset, grown } = openFrame(share, small, plan.size);
            const next = scenes[i + 1];
            const gone = next ? clamp(0, 1, (y - next.from) / plan.opens) : 0;
            // Out of sight, under the next one or not yet up, nothing is painted;
            // the keyboard still gets there.
            frame.style.opacity = share === 0 || gone === 1 ? 0 : '';
            frame.style.setProperty('--inset', inset.map(px).join(' '));
            frame.style.setProperty('--zoom', (1 + ZOOM * (1 - grown)).toFixed(4));
            frame.style.setProperty('--gone', gone.toFixed(3));
            if (share >= OPEN_AT) el.classList.add('is-open');
            else if (share < SHUT_AT) el.classList.remove('is-open');
        });
    }

    let moved = -Infinity;
    const byHand = () => { moved = performance.now(); };
    ['wheel', 'touchstart', 'touchmove'].forEach((type) => window.addEventListener(type, byHand, { passive: true }));

    // While a frame stands nothing on the screen moves, so putting the page back
    // to where it opened cannot be seen: the scroll is simply spent on it.
    const holdBack = () => {
        const now = performance.now();
        const passed = scenes.filter(({ seen, held }) => !seen && window.scrollY >= held - 1);
        if (now - moved > HAND_MS) {
            passed.forEach((scene) => { scene.seen = true; });
            return;
        }
        const [scene] = passed;
        if (!scene) return;
        scene.since ??= now;
        if (now - scene.since > HOLD_MS) scene.seen = true;
        else window.scrollTo({ top: scene.held, behavior: 'instant' });
    };

    let asked = 0;
    window.addEventListener('scroll', () => {
        holdBack();
        cancelAnimationFrame(asked);
        asked = requestAnimationFrame(draw);
    }, { passive: true });

    ScrollTrigger.create({
        trigger: stack,
        start: 'top top',
        end: 'bottom bottom',
        snap: {
            ...REST,
            // settle() minds the direction, and a throw is let run out first.
            directional: false,
            inertia: false,
            snapTo: (progress, self) => {
                const length = self.end - self.start;
                return (settle(plan.spans, self.start + progress * length, self.direction) - self.start) / length;
            },
        },
        onRefresh: () => { plan = lay(); draw(); },
    });

    // A link reached by the keyboard is shown open.
    stack.addEventListener('focusin', ({ target }) => {
        const scene = target.matches(':focus-visible') && scenes.find(({ frame }) => frame === target);
        if (scene) window.scrollTo({ top: scene.held, behavior: 'instant' });
    });
    draw();
}
