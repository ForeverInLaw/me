// The way round the page (.ways, ways.css). It stands open at the top of the
// page, steps aside for whoever scrolls down, and comes back over the page as a
// bar for whoever turns back up.

const TOP = 80;
// How far back up counts as turning back.
const TURN = 60;

export function initWays() {
    const ways = document.querySelector('.ways');
    if (!ways) return;
    let last = window.scrollY;
    let climbed = 0;
    const look = () => {
        const y = window.scrollY;
        climbed = y < last ? climbed + last - y : 0;
        last = y;
        const over = y > TOP;
        ways.classList.toggle('is-over', over);
        ways.classList.toggle('is-open', over && climbed > TURN);
    };
    window.addEventListener('scroll', look, { passive: true });
    look();
}
