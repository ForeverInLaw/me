// The printout on the desk: the year on GitHub in one number, the latest
// commits and the months, as a line printer would have them. Lines are written
// whole; the paper is as wide as it is and cuts them (desk.css).

import { loadGithub } from './github-data.js';

const COMMITS = 5;
const MONTHS = 6;
// How many marks the longest month is drawn with.
const LONGEST = 24;
const DAY_MS = 86_400_000;

/** A commit's subject; of a merged pull request only the branch says anything. */
export const subjectOf = (message) => message.split('\n')[0].replace(/^Merge pull request #\d+ from [^/]+\//, 'Merge ');

/** Contributions by month out of the days of the year, the latest month first. */
export function monthsOf({ start, counts }) {
    const months = new Map();
    counts.forEach((count, day) => {
        const month = new Date(Date.parse(start) + day * DAY_MS).toISOString().slice(0, 7);
        months.set(month, (months.get(month) ?? 0) + count);
    });
    return [...months].map(([month, count]) => ({ month, count })).reverse();
}

const line = (text) => Object.assign(document.createElement('li'), { textContent: text });

const commitLine = ({ url, message }) => line(`${url.split('/').at(-1).slice(0, 7)} ${subjectOf(message)}`);

function monthLines(calendar) {
    const months = monthsOf(calendar).slice(0, MONTHS);
    const most = Math.max(...months.map(({ count }) => count), 1);
    return months.map(({ month, count }) => {
        const name = new Date(month).toLocaleString('en', { month: 'short', timeZone: 'UTC' });
        return line(`${name} ${String(count).padStart(5)} ${'#'.repeat(Math.ceil((count / most) * LONGEST))}`);
    });
}

export async function initSheet() {
    const sheet = document.querySelector('.desk .sheet');
    if (!sheet) return;
    const { totals, commits, calendar } = await loadGithub();
    const rest = `${totals.pullRequests} PRs, ${totals.issues} issues, ${totals.repos} repos`;
    sheet.querySelector('.sheet__total').textContent = totals.commits;
    sheet.querySelector('.sheet__rest').textContent = rest;
    sheet.querySelector('.sheet__commits').replaceChildren(...commits.slice(0, COMMITS).map(commitLine));
    sheet.querySelector('.sheet__months').replaceChildren(...monthLines(calendar));
    // Said for what it means, not for how it is printed.
    sheet.ariaLabel = `The year on GitHub: ${totals.commits} commits, ${rest}`;
}
