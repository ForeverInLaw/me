// The pieces the block of flats is put together from, each one geometry that
// block-build.js sets in many places.

import * as THREE from '../../libs/three/three.min.js';
import { LAMPS, PANE } from './block-measures.js';

export const bare = (geometry) => {
    const plain = geometry.index ? geometry.toNonIndexed() : geometry;
    plain.deleteAttribute('uv');
    return plain;
};

/** A box from one corner to the other. */
export const block = (x0, y0, z0, x1, y1, z1) => bare(new THREE.BoxGeometry(x1 - x0, y1 - y0, z1 - z0).translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2));

/** A round bar between two points, thinner at its end if `tip` says so. */
export function bar(from, to, radius, tip = radius, sides = 6) {
    const [a, b] = [new THREE.Vector3(...from), new THREE.Vector3(...to)];
    const way = b.clone().sub(a);
    const turn = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), way.clone().normalize());
    return bare(new THREE.CylinderGeometry(tip, radius, way.length(), sides, 1, true).applyQuaternion(turn).translate(...a.add(b).multiplyScalar(0.5)));
}

/** A concrete panel a unit square with an opening `[left, bottom, right, top]`. */
export function panel([left, bottom, right, top]) {
    const bevel = 0.012;
    const gap = 0.006 + bevel;
    const outline = new THREE.Shape([[gap, gap], [1 - gap, gap], [1 - gap, 1 - gap], [gap, 1 - gap]].map((p) => new THREE.Vector2(...p)));
    const [l, b, r, t] = [left - bevel, bottom - bevel, right + bevel, top + bevel];
    outline.holes.push(new THREE.Path([[l, b], [l, t], [r, t], [r, b]].map((p) => new THREE.Vector2(...p))));
    const depth = 0.16;
    return bare(new THREE.ExtrudeGeometry(outline, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 1 }).translate(0, 0, -depth - bevel));
}

/** The frame round an opening, with bars across it at the given places. */
export function frame([l, b, r, t], { posts = [], rails = [] }) {
    const [back, front, w] = [PANE + 0.002, PANE + 0.05, 0.026];
    return THREE.mergeGeometries([
        block(l, b, back, r, b + w, front), block(l, t - w, back, r, t, front),
        block(l, b, back, l + w, t, front), block(r - w, b, back, r, t, front),
        ...posts.map((x) => block(x - w * 0.7, b, back, x + w * 0.7, t, front + 0.008)),
        ...rails.map(([x0, x1, y]) => block(x0, y - w / 2, back, x1, y + w / 2, front)),
    ]);
}

/** Ribbed sheet round the three open sides of a balcony. */
export function sheet(z, x0, x1, y0, y1) {
    const ribbed = new THREE.PlaneGeometry(x1 - x0, y1 - y0, 132, 1);
    const at = ribbed.attributes.position;
    for (let i = 0; i < at.count; i++) at.setZ(i, 0.012 * Math.tanh(3 * Math.sin((at.getX(i) / (x1 - x0)) * Math.PI * 44)));
    ribbed.computeVertexNormals();
    ribbed.translate((x0 + x1) / 2, (y0 + y1) / 2, z);
    return THREE.mergeGeometries([bare(ribbed), block(x0, y0, 0, x0 + 0.012, y1, z), block(x1 - 0.012, y0, 0, x1, y1, z)]);
}

export function tree(seed) {
    let state = seed;
    const dice = () => (state = (state * 16807) % 2147483647) / 2147483647;
    const parts = [];
    const grow = (from, way, length, radius, depth) => {
        const to = from.clone().addScaledVector(way, length);
        parts.push(bar(from.toArray(), to.toArray(), radius, radius * 0.72, depth > 3 ? 7 : 4));
        if (!depth) return;
        const forks = depth > 4 ? 2 : 2 + (dice() > 0.45);
        for (let i = 0; i < forks; i++) {
            const bend = new THREE.Vector3(dice() - 0.5, dice() * 0.35, dice() - 0.5).multiplyScalar(depth > 4 ? 0.7 : 1.35);
            grow(to, way.clone().add(bend).normalize(), length * (0.68 + dice() * 0.2), radius * 0.66, depth - 1);
        }
    };
    grow(new THREE.Vector3(0, 0, 0), new THREE.Vector3(0.03, 1, 0.02).normalize(), 0.95, 0.05, 6);
    return THREE.mergeGeometries(parts);
}

export function lampPost() {
    const { height, z } = LAMPS;
    return THREE.mergeGeometries([
        bar([0, 0, z], [0, height - 0.25, z], 0.045, 0.028, 10),
        bar([0, height - 0.25, z], [0, height - 0.04, z - 0.2], 0.028, 0.022, 8),
        bar([0, height - 0.04, z - 0.2], [0, height, z - 0.6], 0.022, 0.02, 8),
        block(-0.05, height - 0.045, z - 0.92, 0.05, height + 0.025, z - 0.56),
        bar([0, 0, z], [0, 0.32, z], 0.07, 0.06, 10),
    ]);
}

/** A soft round light, for the lamps to have some air around them. */
export function glowTexture() {
    const canvas = Object.assign(document.createElement('canvas'), { width: 128, height: 128 });
    const pen = canvas.getContext('2d');
    const fade = pen.createRadialGradient(64, 64, 0, 64, 64, 64);
    [[0, 1], [0.06, 0.85], [0.16, 0.28], [0.45, 0.06], [1, 0]].forEach(([at, alpha]) => fade.addColorStop(at, `rgba(255, 190, 120, ${alpha})`));
    pen.fillStyle = fade;
    pen.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(canvas);
}
