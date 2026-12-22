// assets/github.json (scripts/github-stats.mjs), asked for once: the
// sheet on the desk quotes it and the GitHub section draws the rest.

import { fetchJson } from './remote.js';

const DATA_URL = 'assets/github.json';

let request;

export const loadGithub = () => (request ??= fetchJson(DATA_URL, { cache: 'no-cache' }));
