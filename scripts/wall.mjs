// Prints the wall the works hang on from the shader of the block of flats
// (MASONRY in js/modules/block-shader.js), so that it is one wall all the way
// down the page: assets/wall.webp, a tile of bare masonry to multiply a colour
// by, and the tarred seams between its panels, assets/seam-down.svg and
// assets/seam-across.svg. Run it again whenever the masonry changes: npm run wall
//
// Needs Chrome installed; playwright-core drives it and ships no browser.

import { writeFile } from 'node:fs/promises';
import { chromium } from 'playwright-core';
import { MASONRY, VERTEX } from '../js/modules/block-shader.js';

const ASSETS = new URL('../assets/', import.meta.url);
const SIZE = 1100;
const QUALITY = 0.62;

// One panel. The noise in it does not repeat, so near its far edges it is
// faded into what lies one panel earlier.
const PRINT = `#version 300 es
precision highp float;
uniform float uSize;
out vec4 fragColor;
${MASONRY}
const float FADE = 0.22;
float at(vec2 p) { return masonry(p, 0.0022); }
void main() {
    vec2 p = gl_FragCoord.xy / uSize;
    vec2 k = smoothstep(1.0 - FADE, 1.0, p);
    vec2 q = p + 3.0;
    float tone = mix(mix(at(q), at(q - vec2(1, 0)), k.x), mix(at(q - vec2(0, 1)), at(q - vec2(1)), k.x), k.y);
    fragColor = vec4(vec3(clamp(tone * 0.86, 0.0, 1.0)), 1.0);
}`;

/** Runs in the page: draws the print and gives it back as base64. */
function print({ vertex, fragment, size, quality }) {
    const canvas = Object.assign(document.createElement('canvas'), { width: size, height: size });
    const gl = canvas.getContext('webgl2', { preserveDrawingBuffer: true });
    const program = gl.createProgram();
    [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]].forEach(([type, source]) => {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        gl.attachShader(program, shader);
    });
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const position = gl.getAttribLocation(program, 'position');
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
    gl.uniform1f(gl.getUniformLocation(program, 'uSize'), size);
    gl.viewport(0, 0, size, size);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    return canvas.toDataURL('image/webp', quality).split(',')[1];
}

/** A seam `length` long as an SVG that repeats end to end: tar laid by hand, so neither edge is straight. */
function seam(length, across) {
    const wobble = (i, n, phase) => [1, 3, 7, 16].reduce((sum, k, octave) => sum + Math.sin((i / n) * 2 * Math.PI * k + phase * (octave + 1)) / (octave + 1.2), 0);
    const steps = 110;
    const edge = (side, phase) => Array.from({ length: steps + 1 }, (_, i) => [(i / steps) * length, 8 + side * (3.4 + 1.1 * wobble(i, steps, phase))]);
    const points = [...edge(-1, 0.7), ...edge(1, 2.9).reverse()].map(([along, off]) => (across ? [along, off] : [off, along]).map((n) => n.toFixed(1)).join(' '));
    const [width, height] = across ? [length, 16] : [16, length];
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}"><path fill="#080d22" d="M${points.join('L')}Z"/></svg>\n`;
}

const browser = await chromium.launch({ channel: 'chrome' });
try {
    const page = await browser.newPage();
    const wall = Buffer.from(await page.evaluate(print, { vertex: VERTEX, fragment: PRINT, size: SIZE, quality: QUALITY }), 'base64');
    await writeFile(new URL('wall.webp', ASSETS), wall);
    await writeFile(new URL('seam-down.svg', ASSETS), seam(900, false));
    await writeFile(new URL('seam-across.svg', ASSETS), seam(1300, true));
    console.log(`wall.webp ${Math.round(wall.length / 1024)}K and two seams written`);
} finally {
    await browser.close();
}
