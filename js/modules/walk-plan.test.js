import { test } from 'node:test';
import assert from 'node:assert/strict';

import { planWalk } from './walk-plan.js';

const way = planWalk([3000, 2500, 2000], 1000, 800);

test('the walk goes right, down, back left, down and right again', () => {
    assert.deepEqual(way.at(0), { x: 0, y: 0 });
    assert.deepEqual(way.at(2000), { x: 2000, y: 0 });
    assert.deepEqual(way.at(2000 + 800), { x: 2000, y: 800 });
    assert.deepEqual(way.at(2000 + 800 + 1500), { x: 500, y: 800 });
    assert.deepEqual(way.at(way.length), { x: 1500, y: 1600 });
    assert.deepEqual(way.at(way.length + 999), way.at(way.length));
});

test('every floor hangs under the end of the one before it', () => {
    assert.deepEqual(way.lefts, [0, 500, 500]);
});

test('distanceTo brings a point of any floor to the middle of the screen', () => {
    [[0, 1700], [1, 1800], [2, 1300]].forEach(([floor, x]) => {
        const at = way.at(way.distanceTo(floor, x));
        assert.deepEqual(at, { x: x - 500, y: floor * 800 });
    });
});

test('a floor narrower than the screen is only passed through', () => {
    const narrow = planWalk([600, 600], 1000, 800);
    assert.equal(narrow.length, 800);
    assert.deepEqual(narrow.at(800), { x: 0, y: 800 });
});
