import assert from 'node:assert/strict';
import { test } from 'node:test';
import { monthsOf, subjectOf } from './sheet.js';

test('days add up to their months, the latest first', () => {
    assert.deepEqual(monthsOf({ start: '2026-01-30', counts: [1, 2, 4, 8] }), [
        { month: '2026-02', count: 12 },
        { month: '2026-01', count: 3 },
    ]);
});

test('a merge reads as the branch it brought in', () => {
    assert.equal(subjectOf('Merge pull request #11 from ForeverInLaw/feat/client-joins-server'), 'Merge feat/client-joins-server');
});

test('only the first line of a message is its subject', () => {
    assert.equal(subjectOf('fix(client): keep the link\n\nA longer story.'), 'fix(client): keep the link');
});
