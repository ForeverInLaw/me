import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ago, subjectOf } from './sheet.js';

const now = Date.parse('2026-12-22T05:00:00Z');

test('the time of a commit is told in the largest whole unit', () => {
    assert.equal(ago('2026-12-22T04:30:00Z', now), 'just now');
    assert.equal(ago('2026-12-21T21:00:00Z', now), '8 h ago');
    assert.equal(ago('2026-12-19T04:00:00Z', now), '3 d ago');
});

test('a merge reads as the branch it brought in', () => {
    assert.equal(subjectOf('Merge pull request #11 from ForeverInLaw/feat/client-joins-server'), 'Merge feat/client-joins-server');
});

test('only the first line of a message is its subject', () => {
    assert.equal(subjectOf('fix(client): keep the link\n\nA longer story.'), 'fix(client): keep the link');
});
