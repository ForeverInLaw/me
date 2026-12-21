import { test } from 'node:test';
import assert from 'node:assert/strict';

import { gather, planWalk, restAfter } from './walk-plan.js';

// Right along the first floor, back left along the second.
const way = planWalk([{ from: 500, to: 2500 }, { from: 2300, to: 800 }], 1000, 800);

test('the walk goes right, down and back left', () => {
    assert.deepEqual(way.at(0), { x: 0, y: 0 });
    assert.deepEqual(way.at(2000), { x: 2000, y: 0 });
    assert.deepEqual(way.at(2000 + 800), { x: 2000, y: 800 });
    assert.deepEqual(way.at(way.length), { x: 500, y: 800 });
    assert.deepEqual(way.at(way.length + 999), way.at(way.length));
});

test('each floor starts in the middle of the screen the one above ended on', () => {
    assert.deepEqual(way.lefts, [0, 200]);
});

test('distanceTo brings a point of either floor to the middle of the screen', () => {
    [[0, 1700], [1, 1800]].forEach(([floor, x]) => {
        assert.deepEqual(way.at(way.distanceTo(floor, x)), { x: x - 500, y: floor * 800 });
    });
});

test('windows that fit a screen together share a stop, in either direction', () => {
    const [big, one, two] = [{ left: 0, right: 900 }, { left: 1000, right: 1400 }, { left: 1500, right: 1950 }];
    assert.deepEqual(gather([big, one, two], 1000), [450, 1475]);
    assert.deepEqual(gather([two, one, big], 1000), [1475, 450]);
});

test('a stop is walked on to, never back from', () => {
    const stops = [0, 1000, 2000];
    assert.equal(restAfter(stops, 400, 1), 1000);
    assert.equal(restAfter(stops, 1600, -1), 1000);
    assert.equal(restAfter(stops, 1100, 1), 1100);
    assert.equal(restAfter(stops, 1900, -1), 1900);
    assert.equal(restAfter(stops, 1000, 1), 1000);
});
