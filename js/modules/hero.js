/* global gsap, ScrollTrigger -- loaded as a classic script before the modules (index.html). */
// The opening scene. The year stands as a block of flats at night (block.js)
// and comes home window by window. Scrolling flies the camera to today's
// window and in through it, up to the cover on the wall of the room behind:
// what is playing right now. The flight ends with that cover exactly where the
// page has its own (.np-card__art), so the player can come up over it.
//
// Without WebGL, or with motion reduced, there is no flight: the block is a
// still, or not there, and the player is simply the next thing on the page.

import { BLOCK_CONTEXT, createBlock } from './block.js';
import { TODAY } from './block-measures.js';
import { standBefore, windowUnder } from './camera.js';
import { calendarDays, describeDay } from './day-label.js';
import { loadGithub } from './github-data.js';
import { prefersReducedMotion } from './viewport.js';
import { dayOfWindow, yearTexture } from './year-texture.js';

const RADIANS = Math.PI / 180;
const FOV = 44;
// Past this share of the scroll the camera has arrived and the room holds.
const ARRIVAL = 0.86;
const SCRUB_LAG = 0.5;
// How far the camera gives to the pointer, in windows and radians.
const SWAY = { x: 0.35, y: 0.18, yaw: 0.022 };

const { clamp } = gsap.utils;
const mix = (a, b, t) => a + (b - a) * t;
const smooth = (from, to, t) => {
    const x = clamp(0, 1, (t - from) / (to - from));
    return x * x * (3 - 2 * x);
};

/** Where the scene opens: down on the street, looking back along the year. A narrow screen stands squarer to it. */
function openingView(today, aspect) {
    const narrow = smooth(1.5, 0.5, aspect);
    return {
        x: today.week + mix(6.4, 2.6, narrow),
        y: mix(0.9, 0.8, narrow),
        z: mix(14.5, 15.5, narrow),
        yaw: mix(54, 34, narrow) * RADIANS,
        pitch: mix(16, 14.5, narrow) * RADIANS,
    };
}

/** The camera `t` (0..1) of the way from the street to the poster. */
function flightView(t, start, today, end) {
    const front = { x: today.week + 0.5, y: today.floor + 0.52, z: 2.6 };
    const over = smooth(0, 0.6, t);
    const into = smooth(0.38, 1, t);
    // Straight through the window first; it steps aside for the poster once in the room.
    const aside = smooth(0.74, 1, t);
    const turn = smooth(0, 0.52, t);
    return {
        x: mix(mix(start.x, front.x, over), end.x, aside),
        y: mix(mix(start.y, front.y, over), end.y, aside),
        z: mix(mix(start.z, front.z, over), end.z, into),
        yaw: mix(start.yaw, 0, turn),
        pitch: mix(start.pitch, 0, turn),
        fov: FOV,
    };
}

/** Loads a picture another site serves so that WebGL may read it. */
async function loadCover(src) {
    const image = Object.assign(new Image(), { crossOrigin: 'anonymous', src });
    await image.decode();
    return image;
}

export function initHero() {
    const section = document.querySelector('.night');
    const canvas = section?.querySelector('.night__block');
    if (!canvas?.getContext('webgl2', BLOCK_CONTEXT)) return { hangCover() {}, opened: Promise.resolve(null) };
    const built = createBlock(canvas);
    let block = null;

    const stage = section.querySelector('.night__stage');
    const tip = section.querySelector('.night__tip');
    const music = section.querySelector('.music');
    const flies = !prefersReducedMotion();
    section.classList.toggle('is-flying', flies);

    const state = { t: 0, lit: 0, cover: 0 };
    const pointer = { x: 0, y: 0, swayX: 0, swayY: 0 };
    let year = null; // { today, counts, weekday, dayAt, everyone } once it is known
    let start;
    let end;
    let hover = null;
    let frame = 0;
    let visible = true;

    const measure = () => {
        const box = stage.getBoundingClientRect();
        const size = { width: box.width, height: box.height, fov: FOV };
        start = openingView(year.today, size.width / size.height);
        const art = section.querySelector('.np-card__art')?.getBoundingClientRect();
        if (!flies || !art) return;
        const { poster: [across, up], lo: [, , wall], size: side } = TODAY;
        const at = { x: year.today.week + across, y: year.today.floor + up, z: wall, size: side };
        end = standBefore(at, { left: art.left - box.left, top: art.top - box.top, width: art.width, height: art.height }, size);
    };

    const view = () => {
        const camera = end ? flightView(state.t, start, year.today, end) : { ...start, fov: FOV };
        const give = 1 - smooth(0.3, 0.8, state.t);
        return {
            ...camera,
            x: camera.x + pointer.swayX * SWAY.x * give,
            y: camera.y + pointer.swayY * SWAY.y * give,
            yaw: camera.yaw - pointer.swayX * SWAY.yaw * give,
            // Whoever flies in ahead of the lights finds them on.
            lit: Math.max(state.lit, smooth(0.1, 0.5, state.t) * year.everyone),
            cover: state.cover,
            hover,
        };
    };

    const draw = () => {
        frame = 0;
        if (!year || !visible) return;
        pointer.swayX = mix(pointer.swayX, pointer.x, 0.07);
        pointer.swayY = mix(pointer.swayY, pointer.y, 0.07);
        block.draw(view());
        if (Math.abs(pointer.swayX - pointer.x) + Math.abs(pointer.swayY - pointer.y) > 0.002) redraw();
    };
    function redraw() {
        frame ||= requestAnimationFrame(draw);
    }

    /** What the page's own layers do as the camera goes: CSS reads these (hero.css). */
    const stageLayers = () => {
        stage.style.setProperty('--leave', smooth(0.02, 0.2, state.t).toFixed(3));
        stage.style.setProperty('--arrive', smooth(0.94, 1, state.t).toFixed(3));
        stage.classList.toggle('is-away', state.t > 0.12);
        stage.classList.toggle('is-inside', state.t > 0.97);
        if (state.t > 0.12) letGo();
    };

    /** The window under the pointer lights up and says which day it is. */
    const point = (event) => {
        const box = stage.getBoundingClientRect();
        const x = event.clientX - box.left;
        const y = event.clientY - box.top;
        pointer.x = (x / box.width) * 2 - 1;
        pointer.y = 1 - (y / box.height) * 2;
        const over = state.t < 0.12 && !event.target.closest('a') && windowUnder(view(), (2 * x - box.width) / box.height, 1 - (2 * y) / box.height);
        const day = over ? dayOfWindow(over.week, over.floor, year.weekday, year.counts.length) : -1;
        hover = day >= 0 ? over : null;
        tip.classList.toggle('is-visible', day >= 0);
        if (day >= 0) {
            tip.textContent = describeDay(year.counts[day], year.dayAt(day));
            tip.style.translate = `${clamp(12, box.width - tip.offsetWidth - 12, x + 18)}px ${y + 22}px`;
        }
        redraw();
    };

    const letGo = () => {
        if (!hover) return;
        hover = null;
        tip.classList.remove('is-visible');
        redraw();
    };

    const fly = () => {
        gsap.to(state, {
            t: 1,
            ease: 'none',
            onUpdate: () => {
                stageLayers();
                redraw();
            },
            scrollTrigger: {
                trigger: section,
                start: 'top top',
                end: () => `+=${(section.offsetHeight - stage.offsetHeight) * ARRIVAL}`,
                scrub: SCRUB_LAG,
                invalidateOnRefresh: true,
            },
        });
        // Reached by the keyboard, the player is flown to rather than left unseen.
        music.addEventListener('focusin', () => {
            if (state.t < 0.97) window.scrollTo(0, section.offsetTop + section.offsetHeight - stage.offsetHeight);
        });
    };

    const open = async ({ calendar }) => {
        const dayAt = calendarDays(calendar.start);
        const weekday = dayAt(0).getUTCDay();
        const texture = yearTexture(calendar.counts, weekday);
        await block.setYear(texture);
        // The last window is on once this many weeks are: they straggle a little.
        const everyone = texture.weeks + 9;
        year = { today: texture.today, counts: calendar.counts, weekday, dayAt, everyone };
        measure();

        if (flies && window.scrollY < window.innerHeight / 2) {
            gsap.to(state, { lit: everyone, duration: 2.8, delay: 0.25, ease: 'power1.inOut', onUpdate: redraw });
        } else {
            state.lit = everyone;
        }
        section.classList.add('is-built');
        if (flies) fly();
        redraw();

        new ResizeObserver(() => {
            measure();
            redraw();
        }).observe(stage);
        new IntersectionObserver(([entry]) => {
            visible = entry.isIntersecting;
            if (visible) redraw();
        }).observe(stage);
        // Under a finger it is a tap that asks.
        if (!matchMedia('(hover: hover) and (pointer: fine)').matches) {
            stage.addEventListener('click', point);
            window.addEventListener('scroll', letGo, { passive: true });
            return;
        }
        stage.addEventListener('pointermove', point);
        stage.addEventListener('pointerleave', letGo);
    };

    const opened = Promise.all([loadGithub(), built])
        .then(async ([data, drawn]) => {
            block = drawn;
            if (block) await open(data);
            else section.classList.remove('is-flying');
            return block && { block, today: year.today };
        })
        .catch((error) => {
            section.classList.remove('is-flying');
            console.error('The block could not be built:', error);
            return null;
        });

    let hanging = '';
    return {
        /** Resolves to the `block` and its `today` once it stands, or to `null` if it cannot. */
        opened,
        /** Puts the cover at `src` on the wall of today's room. */
        async hangCover(src) {
            if (src === hanging) return;
            hanging = src;
            try {
                const image = await loadCover(src);
                const wall = await built;
                if (src !== hanging || !wall) return;
                wall.setCover(image);
                gsap.to(state, { cover: 1, duration: 0.8, onUpdate: redraw });
                redraw();
            } catch {
                // The lamp stays on in an empty room; the player shows its own cover.
            }
        },
    };
}
