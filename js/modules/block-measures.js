// The measures of the block of flats that its builder, its shaders and the
// camera all have to agree on. A window is a unit wide and a floor a unit high;
// the facade is the plane z = 0.

export const GROUND = -0.55;
export const ROOF = 7.36;
// Dark weeks past today: the ones not lived yet.
export const SPARE = 14;
// How deep in the wall the panes sit.
export const PANE = -0.14;
export const LAMPS = { every: 9, height: 2.9, z: 3.1 };
// Today's room, from the corner of today's window. It is larger than the window
// lets on, since the camera ends up in it, before the poster on its far wall.
export const TODAY = { lo: [-1.3, -0.35, -1.7], hi: [2.3, 1.35, -0.17], poster: [0.5, 0.52], size: 0.5 };
