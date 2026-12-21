// assets/github.json (scripts/github-stats.mjs), asked for once: the block of
// flats lights its windows from it and the GitHub section draws the rest.

import { fetchJson } from './remote.js';

const DATA_URL = 'assets/github.json';

let request;

export const loadGithub = () => (request ??= fetchJson(DATA_URL, { cache: 'no-cache' }));
