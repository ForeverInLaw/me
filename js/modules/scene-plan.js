// The sums behind the scenes of the works (scenes.js): no page needed.

const clamp = (value, min = 0, max = 1) => Math.min(max, Math.max(min, value));
const mix = (from, to, share) => from + (to - from) * share;
const easeOut = (share) => 1 - (1 - share) ** 3;
const easeInOut = (share) => (share < 0.5 ? 4 * share ** 3 : 1 - (2 - 2 * share) ** 3 / 2);

// The small frame has risen by the first of these shares of the way, and grows
// to the whole screen from the second on.
const RISEN = 0.5;
const GROWS = 0.3;

/**
 * The opening of a frame, `share` of the way through, on a screen `width` by
 * `height`: it rises from under the foot of the screen as `small`
 * (`{ left, top, width, height }`), and grows to fill it. Gives the `inset` to
 * clip by, in the order of CSS, and how far it is `grown`.
 */
export function openFrame(share, small, { width, height }) {
    const below = (1 - easeOut(clamp(share / RISEN))) * (height - small.top);
    const grown = easeInOut(clamp((share - GROWS) / (1 - GROWS)));
    const inset = [
        small.top + below,
        width - small.left - small.width,
        height - small.top - small.height - below,
        small.left,
    ].map((side) => mix(side, 0, grown));
    return { inset, grown };
}

/**
 * Where to come to rest having stopped at `y` while scrolling in `direction`.
 * Within one of the `spans` (`{ from, to }`, in order) nothing moves, so any
 * place will do; between two of them it is the near end of the one ahead. It
 * never leads back, so it cannot fight the hand that scrolls.
 */
export function settle(spans, y, direction) {
    const behind = spans.findLast(({ from }) => from <= y);
    const ahead = spans.find(({ from }) => from > y);
    if (!behind || !ahead || y <= behind.to) return y;
    return direction < 0 ? behind.to : ahead.from;
}

/**
 * Rows of a column `height` tall, of which the one at `focus` (between two of
 * them while it moves on) takes `open` of it. Gives each its `top`, `height`
 * and how far it is `opened`.
 */
export function stretchRows(count, focus, height, open) {
    const thin = (height - open) / (count - 1);
    let top = 0;
    return Array.from({ length: count }, (_, i) => {
        const near = clamp(1 - Math.abs(i - focus));
        const row = { top, height: mix(thin, open, near), opened: near };
        top += row.height;
        return row;
    });
}
