// The sheet on the desk: the year on GitHub in one number, and the latest commits.

import { loadGithub } from './github-data.js';

const COMMITS = 3;
const HOUR_MS = 3_600_000;

/** "just now", "8 h ago", "3 d ago": how long before `now` something was. */
export function ago(at, now = Date.now()) {
    const hours = Math.floor((now - Date.parse(at)) / HOUR_MS);
    if (hours < 1) return 'just now';
    return hours < 24 ? `${hours} h ago` : `${Math.floor(hours / 24)} d ago`;
}

/** A commit's subject; of a merged pull request only the branch says anything. */
export const subjectOf = (message) => message.split('\n')[0].replace(/^Merge pull request #\d+ from [^/]+\//, 'Merge ');

const span = (textContent) => Object.assign(document.createElement('span'), { textContent });

export async function initSheet() {
    const sheet = document.querySelector('.desk .sheet');
    if (!sheet) return;
    const { totals, commits } = await loadGithub();
    const count = (n) => n.toLocaleString('en');
    sheet.querySelector('.sheet__total').textContent = count(totals.commits);
    sheet.querySelector('.sheet__rest').textContent = `commits in a year, ${count(totals.pullRequests)} pull requests, ${count(totals.issues)} issues, ${count(totals.repos)} repos.`;
    sheet.querySelector('.sheet__commits').replaceChildren(...commits.slice(0, COMMITS).map(({ repo, message, at }) => {
        const line = document.createElement('li');
        line.append(span(`${repo.split('/').at(-1)}, ${ago(at)}`), subjectOf(message));
        return line;
    }));
}
