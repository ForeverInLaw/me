// Puts the block of flats together: which piece (block-shapes.js) stands where,
// and what it is painted with (block-materials.js). A column per week of the
// year, a floor per weekday. What differs from flat to flat is drawn from a
// hash of its place, so the house is the same one on every visit.

import * as THREE from '../../libs/three/three.min.js';
import { GROUND, LAMPS, PANE, ROOF, SPARE, TODAY } from './block-measures.js';
import { farMaterial, MASONRY, painted, paneMaterial, roomMaterial, WET } from './block-materials.js';
import { bar, bare, block, frame, glowTexture, lampPost, panel, sheet, tree } from './block-shapes.js';
import { FLOORS } from './year-texture.js';

const { mergeGeometries } = THREE;

// Openings in a unit of wall: left, bottom, right, top (openingOf in the shaders).
const WINDOW = [0.19, 0.24, 0.81, 0.82];
const BALCONY_DOOR = [0.07, 0.1, 0.93, 0.9];
const BALCONY_PAINTS = [[0.13, 0.24, 0.3], [0.36, 0.26, 0.12], [0.3, 0.31, 0.3], [0.1, 0.22, 0.16], [0.32, 0.12, 0.08]];
const LAUNDRY = [[0.6, 0.6, 0.58], [0.45, 0.12, 0.1], [0.14, 0.22, 0.42], [0.55, 0.45, 0.25]];
const STILL = { casts: false, catches: false };

const hash = (x, y = 0) => {
    const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
    return s - Math.floor(s);
};
const pick = (list, chance) => list[Math.floor(chance * list.length)];
const every = (step, columns, at) => Array.from({ length: Math.ceil(columns / step) }, (_, i) => at(i));

/** Sets one geometry in many `places`: `{ x, y, z, turn, size, color }` each. */
function placeIn(scene, geometry, material, places, { casts = true, catches = true } = {}) {
    const mesh = new THREE.InstancedMesh(geometry, material, places.length);
    const spot = new THREE.Object3D();
    places.forEach(({ x, y = 0, z = 0, turn = 0, size = 1, color }, i) => {
        spot.position.set(x, y, z);
        spot.rotation.set(0, turn, 0);
        spot.scale.setScalar(size);
        spot.updateMatrix();
        mesh.setMatrixAt(i, spot.matrix);
        if (color) mesh.setColorAt(i, new THREE.Color(...color));
    });
    mesh.castShadow = casts;
    mesh.receiveShadow = catches;
    mesh.frustumCulled = false;
    scene.add(mesh);
}

function mixPaints(uniforms) {
    const color = (...rgb) => new THREE.Color(...rgb);
    return {
        concrete: painted(uniforms, { color: color(0.5, 0.51, 0.54) }, MASONRY),
        slabs: painted(uniforms, { color: color(0.4, 0.4, 0.42) }, MASONRY),
        white: painted(uniforms, { color: color(0.62, 0.63, 0.65), roughness: 0.6 }),
        steel: painted(uniforms, { color: color(0.3, 0.31, 0.33), roughness: 0.5, metalness: 0.3 }),
        // Whatever colour each place asks for.
        paint: painted(uniforms, { roughness: 0.55, side: THREE.DoubleSide }),
        bark: painted(uniforms, { color: color(0.07, 0.06, 0.055) }),
    };
}

function addWalls({ place, paints, plain, loggias, today, isToday }) {
    place(panel(WINDOW), paints.concrete, plain);
    place(panel(BALCONY_DOOR), paints.concrete, loggias);
    place(block(0.165, 0.205, -0.02, 0.835, 0.226, 0.055), paints.white, plain);

    const glazed = plain.filter((cell) => !isToday(cell));
    const leftHanded = ({ x, y }) => hash(x, y + 0.5) < 0.5;
    place(frame(WINDOW, { posts: [0.41], rails: [[0.19, 0.41, 0.66]] }), paints.white, glazed.filter(leftHanded), { casts: false });
    place(frame(WINDOW, { posts: [0.59], rails: [[0.59, 0.81, 0.66]] }), paints.white, glazed.filter((cell) => !leftHanded(cell)), { casts: false });
    place(frame(BALCONY_DOOR, { posts: [0.36, 0.62], rails: [[0.07, 0.36, 0.42], [0.62, 0.93, 0.42]] }), paints.white, loggias, { casts: false });

    // Today's window stands open, both leaves out over the street.
    place(frame([0, 0.25, 0.3, 0.81], {}).translate(0, 0, -PANE - 0.025), paints.white, [
        { x: today.week + 0.2, y: today.floor, z: -0.02, turn: -1.95 },
        { x: today.week + 0.8, y: today.floor, z: -0.02, turn: -1.2 },
    ]);
}

/** A slab each, and whatever the household put round it: paint, glazing, washing. */
function addBalconies({ place, paints, loggias }) {
    // Most of a stack is painted alike.
    const balconies = loggias.map(({ x, y }) => ({ x, y, color: pick(BALCONY_PAINTS, hash(hash(x, y) < 0.68 ? x : x + y * 13.7)) }));
    place(block(0.02, 0.02, -0.02, 0.98, 0.085, 0.5), paints.slabs, balconies);
    place(sheet(0.47, 0.04, 0.96, 0.1, 0.43), paints.paint, balconies);
    place(mergeGeometries([block(0.03, 0.43, 0.445, 0.97, 0.455, 0.49), block(0.03, 0.43, 0, 0.055, 0.455, 0.47), block(0.945, 0.43, 0, 0.97, 0.455, 0.47)]), paints.steel, balconies);

    const isGlazed = ({ x, y }) => hash(x + 3, y * 2.3) < 0.34;
    place(mergeGeometries([
        ...[0.045, 0.27, 0.5, 0.73, 0.955].map((x) => block(x - 0.013, 0.45, 0.455, x + 0.013, 0.98, 0.482)),
        ...[0.045, 0.955].map((x) => block(x - 0.012, 0.45, 0.22, x + 0.012, 0.98, 0.245)),
        block(0.03, 0.955, 0, 0.97, 0.985, 0.485),
        block(0.045, 0.75, 0.46, 0.955, 0.768, 0.478),
    ]), paints.white, balconies.filter(isGlazed));

    const lines = balconies.filter((cell) => !isGlazed(cell) && hash(cell.x + 9, cell.y * 5.1) > 0.72);
    place(bar([0.02, 0.862, 0.4], [0.98, 0.862, 0.4], 0.004), paints.steel, lines);
    place(block(0, -0.24, -0.003, 0.13, 0, 0.003), paints.paint, lines.flatMap(({ x, y }) => [0.16, 0.36, 0.52, 0.74]
        .filter((_, i) => hash(x + i, y) > 0.25)
        .map((at, i) => ({ x: x + at, y: y + 0.86, z: 0.4, size: 0.7 + hash(x + i, y + 4) * 0.5, color: pick(LAUNDRY, hash(x * 3 + i, y)) }))));
}

/** What people have hung on the wall, and the rain pipes. */
function addFittings({ place, paints, plain, columns, isToday }) {
    const coolers = plain.filter((cell) => !isToday(cell) && hash(cell.x + 1.3, cell.y + 7) < 0.13);
    const fan = bare(new THREE.TorusGeometry(0.062, 0.007, 6, 28).translate(0.105, 0.09, 0.158));
    place(
        mergeGeometries([block(0, 0, 0.03, 0.29, 0.18, 0.155), fan, block(0.03, -0.02, 0, 0.05, 0, 0.15), block(0.24, -0.02, 0, 0.26, 0, 0.15)]),
        paints.white,
        coolers.map(({ x, y }) => ({ x: x + 0.56, y: y + 0.015 })),
    );
    const bowl = bare(new THREE.SphereGeometry(0.17, 20, 8, 0, Math.PI * 2, 0, 0.75).scale(1, 0.55, 1).translate(0, -0.09, 0).rotateX(-1.15).translate(0, 0, 0.12));
    place(
        mergeGeometries([bowl, bar([0, 0, 0], [0, 0, 0.13], 0.01), bar([0, -0.06, 0.13], [0, 0.03, 0.26], 0.006)]),
        paints.paint,
        plain.filter(({ x, y }) => hash(x + 5.3, y + 1) > 0.94).map(({ x, y }) => ({ x: x + 0.09, y: y + 0.62, turn: 0.5, color: [0.5, 0.5, 0.52] })),
    );
    const brackets = Array.from({ length: FLOORS + 1 }, (_, y) => block(-0.034, y - 0.02, 0, 0.034, y + 0.02, 0.082));
    place(mergeGeometries([bar([0, GROUND, 0.05], [0, 7.3, 0.05], 0.026, 0.026, 10), ...brackets]), paints.steel, every(8, columns, (i) => ({ x: i * 8 + 4 })));
}

/** The plinth under the first floor, the roof over the last, and the bulk behind. */
function addShell({ scene, place, paints, columns }) {
    const row = Array.from({ length: columns }, (_, x) => ({ x }));
    place(mergeGeometries([block(0, GROUND, -0.18, 1, -0.02, 0.035), block(0, -0.045, 0, 1, -0.012, 0.055)]), paints.slabs, row);
    place(block(0.36, -0.32, 0.03, 0.64, -0.17, 0.04), paints.steel, row);
    place(mergeGeometries([block(0, FLOORS, -0.2, 1, ROOF - 0.03, 0.02), block(-0.002, ROOF - 0.04, -0.22, 1.002, ROOF, 0.06)]), paints.concrete, row);

    // Lift housings and aerials.
    place(
        mergeGeometries([block(0, ROOF - 0.1, -3.4, 2.6, 8.5, -1.2), block(-0.08, 8.5, -3.5, 2.68, 8.58, -1.1), block(3.4, ROOF - 0.1, -1.4, 3.8, 7.9, -1)]),
        paints.slabs,
        every(14, columns, (i) => ({ x: i * 14 + 3 })),
    );
    const rungs = [8.5, 8.75, 9].flatMap((y, i) => [
        block(-0.36 + i * 0.05, y, -0.606, 0.36 - i * 0.05, y + 0.012, -0.594),
        ...[-0.28, -0.14, 0.14, 0.28].map((x) => block(x - 0.004, y - 0.12, -0.606, x + 0.004, y + 0.12, -0.594)),
    ]);
    place(mergeGeometries([bar([0, 7.2, -0.6], [0, 9.2, -0.6], 0.016), ...rungs]), paints.steel, every(5, columns, (i) => ({ x: i * 5 + 1 + hash(i) * 3, z: -hash(i, 2) * 0.6, turn: hash(i, 3) - 0.5 })));

    const ends = new THREE.Mesh(mergeGeometries([block(-0.12, GROUND, -9, 0, ROOF, 0), block(columns, GROUND, -9, columns + 0.12, ROOF, 0)]), paints.concrete);
    ends.castShadow = true;
    scene.add(ends, new THREE.Mesh(block(0, GROUND, -9, columns, 7.2, -1.75), paints.slabs));
}

/** The panes, with the rooms drawn in them, and today's room, which is a real one. */
function addRooms({ scene, place, uniforms, cells, today, isToday }) {
    const pane = bare(new THREE.PlaneGeometry(1, 1).translate(0.5, 0.5, PANE));
    place(pane, paneMaterial(uniforms), cells.filter((cell) => !isToday(cell)), STILL);
    const room = block(...TODAY.lo, ...TODAY.hi).translate(today.week, today.floor, 0);
    scene.add(new THREE.Mesh(room, roomMaterial(uniforms, { side: THREE.BackSide })));
}

function addLamps({ scene, place, paints, today }) {
    const posts = Array.from({ length: 13 }, (_, i) => ({ x: today.week + 4.5 + (i - 9) * LAMPS.every, y: GROUND }));
    place(lampPost(), paints.steel, posts);
    // The air round a lamp is seen through whatever is before it.
    const glow = new THREE.SpriteMaterial({ map: glowTexture(), color: new THREE.Color(1.6, 0.9, 0.42), blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false });
    posts.forEach(({ x }) => {
        const sprite = new THREE.Sprite(glow);
        sprite.position.set(x, GROUND + LAMPS.height - 0.1, LAMPS.z - 0.74);
        sprite.scale.setScalar(4.2);
        scene.add(sprite);
    });
    return glow;
}

/** Pavement, wet asphalt, bare trees, and other blocks too far to have days of their own. */
function addStreet({ scene, place, paints, uniforms, columns, today }) {
    const pavement = new THREE.Mesh(mergeGeometries([
        block(-60, GROUND - 0.1, -10, columns + 40, GROUND + 0.05, 1.9),
        block(-60, GROUND - 0.1, 1.9, columns + 40, GROUND + 0.075, 1.98),
    ]), paints.slabs);
    pavement.receiveShadow = true;

    const asphalt = new THREE.Reflector(new THREE.PlaneGeometry(900, 700), { shader: WET, multisample: 0 });
    Object.assign(asphalt.material.uniforms, uniforms);
    asphalt.rotation.x = -Math.PI / 2;
    asphalt.position.set(today.week, GROUND, 0);
    scene.add(pavement, asphalt);

    [7, 2024].forEach((seed, kind) => {
        place(tree(seed), paints.bark, Array.from({ length: 6 }, (_, i) => ({
            x: today.week - 3.4 - (i * 2 + kind) * 5.3 - hash(i, kind) * 1.6,
            y: GROUND,
            z: 1.45,
            turn: hash(i, kind + 5) * 6,
            size: 0.8 + hash(i, kind + 8) * 0.35,
        })));
    });
    place(block(-3.2, 0, -2, 3.2, 8.5, 2), farMaterial(uniforms), Array.from({ length: 46 }, (_, i) => ({
        x: today.week + 40 - i * 6.2 - hash(i) * 5,
        y: GROUND,
        z: i % 3 ? -38 - hash(i, 1) * 90 : 42 + hash(i, 1) * 50,
        size: 0.8 + hash(i, 2) * 0.9,
    })), STILL);
    return asphalt;
}

/**
 * Builds the block into `scene` for a year `weeks` long that ends on `today`.
 * Returns what a view of it still has to steer: the `asphalt`, which mirrors
 * the scene, and the `glow` of the street lamps.
 */
export function buildBlock(scene, uniforms, weeks, today) {
    const columns = weeks + SPARE;
    const cells = Array.from({ length: columns * FLOORS }, (_, i) => ({ x: i % columns, y: Math.floor(i / columns) }));
    // As in the shaders: every fourth stack has balconies, but not today's.
    const isLoggia = ({ x }) => x % 4 === 1 && x !== today.week;
    const site = {
        scene, uniforms, columns, cells, today,
        paints: mixPaints(uniforms),
        plain: cells.filter((cell) => !isLoggia(cell)),
        loggias: cells.filter(isLoggia),
        isToday: ({ x, y }) => x === today.week && y === today.floor,
        place: (...piece) => placeIn(scene, ...piece),
    };
    [addWalls, addBalconies, addFittings, addShell, addRooms].forEach((add) => add(site));
    return { glow: addLamps(site), asphalt: addStreet(site) };
}
