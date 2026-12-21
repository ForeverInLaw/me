// The other works on one screen (rows.css). Scrolling past stretches one row
// after another open, and so does pointing at one; on a touch screen the first
// tap opens a row and the next one follows its link.

import { stretchRows } from './scene-plan.js';
import { isUpright, typeReady, widthPerPixel } from './type-fit.js';
import { prefersReducedMotion } from './viewport.js';

// The share of the screen the open row takes, and the longest name's of its width.
const OPEN = 0.54;
const OPEN_UPRIGHT = 0.62;
const LONGEST = 0.43;
const LONGEST_UPRIGHT = 0.56;
// Scrolling this share of a screen moves on by a row.
const STEP = 0.2;
const EASE = 0.14;
// Capitals take this much of the font size, and start that far down its line.
const CAPITALS = 0.69;
const HEADROOM = 0.15;
// How tall the capitals are and where they start, in shares of the row.
const SHUT_NAME = { tall: 0.6, top: 0.2 };
const OPEN_NAME = { tall: 0.44, top: 0.08 };
const OPEN_NAME_UPRIGHT = { tall: 0.17, top: 0.05 };

const mix = (from, to, share) => from + (to - from) * share;
const smooth = (share) => share * share * (3 - 2 * share);

export function initRows() {
    const section = document.querySelector('.rows');
    if (!section || prefersReducedMotion()) return;
    const stage = section.querySelector('.rows__stage');
    const rows = Array.from(stage.querySelectorAll('.row'), (el) => {
        // The rows are all in one place, so a link to one leads to its turn.
        const turn = Object.assign(document.createElement('span'), { className: 'rows__turn', id: el.id });
        el.removeAttribute('id');
        section.prepend(turn);
        return { el, turn, title: el.querySelector('h3') };
    });
    const last = rows.length - 1;
    section.classList.add('is-live');

    let plan;
    let focus = 0;
    let pointed = null;
    let frame = 0;

    const lay = () => {
        const upright = isUpright(stage);
        section.classList.toggle('is-upright', upright);
        const { clientWidth: width, clientHeight: height } = stage;
        const longest = Math.max(...rows.map(({ title }) => widthPerPixel(title)));
        const size = (width * (upright ? LONGEST_UPRIGHT : LONGEST)) / longest;
        const open = height * (upright ? OPEN_UPRIGHT : OPEN);
        stage.style.setProperty('--name-size', `${size.toFixed(1)}px`);
        stage.style.setProperty('--open', `${open.toFixed(1)}px`);
        rows.forEach(({ turn }, i) => { turn.style.top = `${i * STEP * height}px`; });
        section.style.height = `${height * (1 + last * STEP)}px`;
        plan = { size, open, height, name: upright ? OPEN_NAME_UPRIGHT : OPEN_NAME };
    };
    const top = () => section.getBoundingClientRect().top + window.scrollY;
    const scrolledTo = () => {
        const share = (window.scrollY - top()) / (plan.height * STEP);
        return Math.round(Math.min(last, Math.max(0, share)));
    };

    const draw = () => {
        const goal = pointed ?? scrolledTo();
        focus = Math.abs(goal - focus) < 0.002 ? goal : mix(focus, goal, EASE);
        stretchRows(rows.length, focus, plan.height, plan.open).forEach((row, i) => {
            const { el, title } = rows[i];
            const opened = smooth(row.opened);
            const tall = row.height * mix(SHUT_NAME.tall, plan.name.tall, opened);
            const stretch = tall / (plan.size * CAPITALS);
            const down = row.height * mix(SHUT_NAME.top, plan.name.top, opened) - HEADROOM * plan.size * stretch;
            el.style.transform = `translateY(${row.top.toFixed(2)}px)`;
            // A hair over, so that no line of the wall shows between two.
            el.style.height = `${(row.height + 0.6).toFixed(2)}px`;
            el.style.setProperty('--opened', opened.toFixed(3));
            title.style.transform = `translateY(${down.toFixed(2)}px) scaleY(${stretch.toFixed(3)})`;
        });
        frame = focus === goal ? 0 : requestAnimationFrame(draw);
    };
    const wake = () => { frame ||= requestAnimationFrame(draw); };
    const point = (i) => { pointed = i; wake(); };
    const goTo = (i) => window.scrollTo({ top: top() + i * STEP * plan.height, behavior: 'smooth' });

    rows.forEach(({ el }, i) => {
        el.addEventListener('pointermove', ({ pointerType }) => { if (pointerType === 'mouse') point(i); });
        el.addEventListener('focusin', () => { if (el.matches(':has(:focus-visible)')) point(i); });
        el.addEventListener('click', (event) => {
            if (Math.abs(focus - i) < 0.5) return;
            event.preventDefault();
            goTo(i);
        });
    });
    window.addEventListener('scroll', () => { pointed = null; wake(); }, { passive: true });
    const settle = () => { lay(); wake(); };
    window.addEventListener('resize', settle);
    lay();
    draw();
    typeReady().then(settle);
}
