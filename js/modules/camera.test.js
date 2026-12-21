import { test } from 'node:test';
import assert from 'node:assert/strict';

import { focalOf, standBefore, windowUnder } from './camera.js';

test('looking straight on, the middle of the screen is the window ahead', () => {
    const view = { x: 12.5, y: 3.5, z: 5, yaw: 0, pitch: 0, fov: 44 };
    assert.deepEqual(windowUnder(view, 0, 0), { week: 12, floor: 3 });
    assert.deepEqual(windowUnder(view, 1.2 * focalOf(44) / 5, 0), { week: 13, floor: 3 });
});

test('turned left, the camera sees earlier weeks, and nothing past the vanishing point', () => {
    const view = { x: 50.5, y: 2, z: 10, yaw: Math.PI / 4, pitch: 0, fov: 44 };
    assert.equal(windowUnder(view, 0, 0).week, 40);
    assert.equal(windowUnder({ ...view, yaw: Math.PI / 2 + 0.1 }, 0, 0), null);
});

test('standBefore fills the given box of the screen with the poster', () => {
    const screen = { width: 1440, height: 900, fov: 44 };
    const poster = { x: 52.5, y: 5.52, z: -1.7, size: 0.5 };
    const rect = { left: 130, top: 189, width: 522, height: 522 };
    const view = standBefore(poster, rect, screen);
    const scale = (focalOf(screen.fov) * screen.height) / 2 / (view.z - poster.z);
    const left = screen.width / 2 + (poster.x - poster.size / 2 - view.x) * scale;
    const top = screen.height / 2 - (poster.y + poster.size / 2 - view.y) * scale;
    assert.ok(Math.abs(left - rect.left) < 1e-6);
    assert.ok(Math.abs(top - rect.top) < 1e-6);
    assert.ok(Math.abs(poster.size * scale - rect.width) < 1e-6);
});
