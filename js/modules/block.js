// Draws the block of flats (block-shader.js) on a canvas. It holds no clock:
// a frame is drawn when whoever owns the scene asks for one, so a page at rest
// costs nothing.

import { FRAGMENT, VERTEX } from './block-shader.js';
import { focalOf, lookMatrix } from './camera.js';
import { FLOORS } from './year-texture.js';

// One triangle that covers the whole clip space.
const COVER = new Float32Array([-1, -1, 3, -1, -1, 3]);
export const BLOCK_CONTEXT = { alpha: true, antialias: false, powerPreference: 'high-performance' };
const UNIFORMS = ['uRes', 'uCam', 'uLook', 'uFocal', 'uShift', 'uDays', 'uWeeks', 'uLit', 'uToday', 'uHover', 'uCover', 'uCoverOn', 'uDawn'];

const MAX_PIXEL_RATIO = 1.5;
// Frames slower than this, several in a row, and the picture gives up some
// sharpness rather than the scroll its smoothness.
const SLOW_FRAME_MS = 26;
const SLOW_FRAMES = 6;
const MIN_QUALITY = 0.45;
const BUILD_POLL_MS = 30;

function addShader(gl, program, type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    return shader;
}

/**
 * The linked program, in use and fed its one triangle. Building it takes the
 * driver up to a second, and asking how it went makes the page wait that long:
 * where the browser can say when it is done, it is only asked then.
 */
async function createProgram(gl) {
    // Asked for ahead of the build: only then does the answer come without a wait.
    const parallel = gl.getExtension('KHR_parallel_shader_compile');
    const program = gl.createProgram();
    const shaders = [addShader(gl, program, gl.VERTEX_SHADER, VERTEX), addShader(gl, program, gl.FRAGMENT_SHADER, FRAGMENT)];
    gl.linkProgram(program);
    while (parallel && !gl.isContextLost() && !gl.getProgramParameter(program, parallel.COMPLETION_STATUS_KHR)) {
        await new Promise((resolve) => { setTimeout(resolve, BUILD_POLL_MS); });
    }
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
        throw new Error(`Block shader: ${shaders.map((shader) => gl.getShaderInfoLog(shader)).join('')}${gl.getProgramInfoLog(program)}`);
    }
    gl.useProgram(program);

    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, COVER, gl.STATIC_DRAW);
    const position = gl.getAttribLocation(program, 'position');
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
    return program;
}

/** A texture on `unit` holding one dark pixel until it is given something. */
function createTexture(gl, unit, filter) {
    gl.activeTexture(gl.TEXTURE0 + unit);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([0, 0, 0, 255]));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filter === gl.NEAREST ? gl.NEAREST : gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
}

/**
 * The block on `canvas`, once it is built, or `null` where there is no WebGL2
 * to draw it with.
 * `setYear` takes what yearTexture() returns, `setCover` a decoded image, and
 * `draw` a view: the camera (x, y, z, yaw, pitch, fov, `shift`), how many weeks are
 * `lit`, the `dawn` (0..1), the `cover`'s strength and the `hover`ed window.
 */
export async function createBlock(canvas) {
    const gl = canvas.getContext('webgl2', BLOCK_CONTEXT);
    if (!gl) return null;

    let program;
    try {
        program = await createProgram(gl);
    } catch (error) {
        console.error(error);
        return null;
    }
    const at = Object.fromEntries(UNIFORMS.map((name) => [name, gl.getUniformLocation(program, name)]));
    createTexture(gl, 0, gl.NEAREST);
    createTexture(gl, 1, gl.LINEAR);
    gl.uniform1i(at.uDays, 0);
    gl.uniform1i(at.uCover, 1);

    let quality = 1;
    let last = 0;
    let slow = 0;

    const resize = () => {
        const ratio = Math.min(devicePixelRatio, MAX_PIXEL_RATIO) * quality;
        const width = Math.max(1, Math.round(canvas.clientWidth * ratio));
        const height = Math.max(1, Math.round(canvas.clientHeight * ratio));
        if (canvas.width === width && canvas.height === height) return;
        canvas.width = width;
        canvas.height = height;
        gl.viewport(0, 0, width, height);
    };

    // Only frames that follow one another say anything about speed; a gap is
    // a scene that was at rest.
    const pace = (now) => {
        const took = now - last;
        last = now;
        if (took > 200) return;
        slow = took > SLOW_FRAME_MS ? slow + 1 : 0;
        if (slow < SLOW_FRAMES || quality <= MIN_QUALITY) return;
        quality = Math.max(MIN_QUALITY, quality * 0.75);
        slow = 0;
    };

    return {
        setYear({ weeks, texels, today }) {
            gl.activeTexture(gl.TEXTURE0);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, weeks, FLOORS, 0, gl.RGBA, gl.UNSIGNED_BYTE, texels);
            gl.uniform1f(at.uWeeks, weeks);
            gl.uniform2f(at.uToday, today.week, today.floor);
        },
        setCover(image) {
            gl.activeTexture(gl.TEXTURE1);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
            gl.generateMipmap(gl.TEXTURE_2D);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        },
        draw(view) {
            pace(performance.now());
            resize();
            gl.uniform2f(at.uRes, canvas.width, canvas.height);
            gl.uniform3f(at.uCam, view.x, view.y, view.z);
            gl.uniformMatrix3fv(at.uLook, false, lookMatrix(view));
            gl.uniform1f(at.uFocal, focalOf(view.fov));
            gl.uniform1f(at.uShift, view.shift ?? 0);
            gl.uniform1f(at.uLit, view.lit);
            gl.uniform1f(at.uDawn, view.dawn ?? 0);
            gl.uniform1f(at.uCoverOn, view.cover ?? 0);
            gl.uniform3f(at.uHover, view.hover?.week ?? -9, view.hover?.floor ?? -9, view.hover ? 1 : 0);
            gl.drawArrays(gl.TRIANGLES, 0, 3);
        },
    };
}
