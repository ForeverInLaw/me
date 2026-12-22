// The way to the block of flats (block-view.js) that costs nothing where it
// cannot be shown: three.js is only fetched once there is WebGL2 to use it with.

export const BLOCK_CONTEXT = { alpha: true, antialias: true, powerPreference: 'high-performance' };

/**
 * The block on `canvas`, or `null` where there is no WebGL2 to draw it with.
 * `setYear` takes what yearTexture() returns and resolves once the house can be
 * drawn; `setCover` takes a decoded image. `draw` takes a view: the camera (x, y,
 * z, yaw, pitch, fov, `shift`), how many weeks are `lit`, the `dawn` (0..1), the
 * `cover`'s strength and the `hover`ed window. Given another canvas as well, it
 * draws at that one's size and copies the picture there: one house, two places.
 */
export async function createBlock(canvas) {
    const context = canvas.getContext('webgl2', BLOCK_CONTEXT);
    if (!context) return null;
    const { createView } = await import('./block-view.js');
    return createView(canvas, context);
}
