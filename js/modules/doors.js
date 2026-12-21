// The window beside the list of the other projects (doors.css). Pointing at a
// name, or reaching it by the keyboard, draws its curtains aside and shows that
// project; for one with no picture they stay shut, lit from behind in its colour.

const el = (className, ...children) => {
    const node = Object.assign(document.createElement('div'), { className });
    node.append(...children);
    return node;
};

export function initDoors() {
    const section = document.querySelector('.doors');
    const links = Array.from(section?.querySelectorAll('.door__link') ?? []);
    if (!links.length) return;

    const shots = new Map(links.filter((link) => link.dataset.shot).map((link) => [
        link,
        Object.assign(new Image(), { loading: 'lazy', decoding: 'async', alt: '', src: link.dataset.shot }),
    ]));
    const room = el('flat__room doors__room', ...shots.values(), el('doors__curtain'), el('doors__curtain'));
    const opening = el('flat__window', el('flat__pane', room));
    const view = el('flat doors__window is-lit', opening);
    view.ariaHidden = 'true';

    const show = (link) => {
        const shot = shots.get(link);
        view.style.setProperty('--light', link.parentElement.style.getPropertyValue('--light'));
        view.classList.toggle('is-open', Boolean(shot));
        // Behind closed curtains the last picture stays where it was.
        if (shot) shots.forEach((other) => other.classList.toggle('is-shown', other === shot));
    };
    const ask = (event) => {
        const link = event.target.closest('.door__link');
        if (link) show(link);
    };
    section.addEventListener('pointerover', ask);
    section.addEventListener('focusin', ask);

    show(links[0]);
    view.classList.remove('is-open');
    section.append(view);
}
