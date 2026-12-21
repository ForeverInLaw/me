import { test } from 'node:test';
import assert from 'node:assert/strict';

import { dayOfWindow, yearTexture } from './year-texture.js';

// Ten days from a Wednesday: four in the first week, six in the second.
const COUNTS = [1, 0, 0, 0, 5, 0, 0, 90, 0, 2];
const WEDNESDAY = 3;

test('days fill the block week by week, Sunday on the top floor', () => {
    const { weeks, today } = yearTexture(COUNTS, WEDNESDAY);
    assert.equal(weeks, 2);
    assert.deepEqual(today, { week: 1, floor: 1 }); // a Friday
});

test('only the loudest day is marked, and empty days stay dark', () => {
    const { weeks, texels } = yearTexture(COUNTS, WEDNESDAY);
    const at = (week, weekday) => (weekday * weeks + week) * 4;
    assert.equal(texels[at(1, 3) + 1], 255);
    assert.equal(texels.filter((_, i) => i % 4 === 1 && texels[i]).length, 1);
    assert.equal(texels[at(0, 4)], 0);
});

test('dayOfWindow is the way back, and -1 where nobody lives', () => {
    assert.equal(dayOfWindow(0, 3, WEDNESDAY, COUNTS.length), 0);
    assert.equal(dayOfWindow(1, 1, WEDNESDAY, COUNTS.length), 9);
    assert.equal(dayOfWindow(0, 6, WEDNESDAY, COUNTS.length), -1);
    assert.equal(dayOfWindow(1, 0, WEDNESDAY, COUNTS.length), -1);
    assert.equal(dayOfWindow(0, 7, WEDNESDAY, COUNTS.length), -1);
});
