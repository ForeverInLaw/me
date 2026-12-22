// The block of flats on a canvas: the renderer, the sky's light on it and the
// camera before it. It holds no clock: a frame is drawn when whoever owns the
// scene asks for one, so a page at rest costs nothing. Loaded by block.js, and
// only where there is WebGL2, since it brings three.js with it.

import * as THREE from '../../libs/three/three.min.js';
import { buildBlock } from './block-build.js';
import { FLOORS } from './year-texture.js';

const MAX_PIXEL_RATIO = 1.5;
// Frames slower than this, several in a row, and the picture gives up the
// mirror in the asphalt, then some sharpness, rather than the scroll its smoothness.
const SLOW_FRAME_MS = 26;
const SLOW_FRAMES = 6;
const MIN_QUALITY = 0.45;

const NIGHT = { high: new THREE.Color(0.02, 0.042, 0.115), low: new THREE.Color(0.012, 0.016, 0.034), beam: new THREE.Color(0.1, 0.17, 0.36) };
const MORNING = { high: new THREE.Color(0.2, 0.24, 0.36), low: new THREE.Color(0.16, 0.12, 0.11), beam: new THREE.Color(1.25, 0.68, 0.36) };

function createRenderer(canvas, context) {
    // A shoulder on the highlights, so a bright room keeps its colour.
    THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(
        'vec3 CustomToneMapping( vec3 color ) { return color; }',
        'vec3 CustomToneMapping( vec3 color ) { return 1.0 - exp( -color * 1.55 ); }',
    );
    const renderer = new THREE.WebGLRenderer({ canvas, context, alpha: true });
    renderer.setClearColor(0x000000, 0);
    renderer.toneMapping = THREE.CustomToneMapping;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.autoUpdate = false;
    // Asking how a shader went makes the page wait for it.
    renderer.debug.checkShaderErrors = false;
    return renderer;
}

function createUniforms() {
    const dark = new THREE.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1);
    dark.needsUpdate = true;
    return {
        uDays: { value: dark }, // a texel per day: r = level 0..4, g = the year's loudest day
        uWeeks: { value: 1 },
        uLit: { value: 0 }, // how many weeks have their lights on, from the left
        uToday: { value: new THREE.Vector2() }, // today's window: week, floor
        uHover: { value: new THREE.Vector3() }, // the window under the pointer: week, floor, strength
        uCover: { value: dark }, // what is playing, on the wall of today's room
        uCoverOn: { value: 0 },
        uDawn: { value: 0 }, // 0 night, 1 morning
    };
}

/** The sky from above and the moon, or the sun, from the left; the one shadow falls once. */
function createLight(scene) {
    const sky = new THREE.HemisphereLight(0xffffff, 0xffffff, Math.PI);
    const beam = new THREE.DirectionalLight(0xffffff, Math.PI);
    beam.castShadow = true;
    beam.shadow.mapSize.set(4096, 2048);
    Object.assign(beam.shadow.camera, { left: -44, right: 16, top: 14, bottom: -8, near: 1, far: 80 });
    beam.shadow.normalBias = 0.012;
    beam.shadow.bias = -0.0004;
    scene.add(sky, beam, beam.target);
    return {
        fallOn(week) {
            beam.target.position.set(week, 3, 0);
            beam.position.set(week - 16, 27, 24);
        },
        setDawn(dawn) {
            sky.color.lerpColors(NIGHT.high, MORNING.high, dawn);
            sky.groundColor.lerpColors(NIGHT.low, MORNING.low, dawn);
            beam.color.lerpColors(NIGHT.beam, MORNING.beam, dawn);
        },
    };
}

/** Says when the last several frames in a row were slow. Only frames that follow one another count; a gap is a scene at rest. */
function createPace(onSlow) {
    let last = 0;
    let slow = 0;
    return (now) => {
        const took = now - last;
        last = now;
        if (took > 200) return;
        slow = took > SLOW_FRAME_MS ? slow + 1 : 0;
        if (slow < SLOW_FRAMES) return;
        slow = 0;
        onSlow();
    };
}

function aimCamera(camera, view, aspect) {
    camera.position.set(view.x, view.y, view.z);
    camera.rotation.set(view.pitch, view.yaw, 0, 'YXZ');
    camera.fov = view.fov;
    camera.aspect = aspect;
    camera.updateProjectionMatrix();
    // Slides the picture up the lens, uprights kept upright.
    camera.projectionMatrix.elements[9] = view.shift ?? 0;
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
}

/** See createBlock() in block.js for what it returns. */
export function createView(canvas, context) {
    const renderer = createRenderer(canvas, context);
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(44, 1, 0.05, 600);
    const uniforms = createUniforms();
    const light = createLight(scene);
    const size = new THREE.Vector2();
    let quality = 1;
    let glow;
    let asphalt;
    let mirrors = true;

    const stopMirroring = () => {
        asphalt.onBeforeRender = () => {};
        renderer.setRenderTarget(asphalt.getRenderTarget());
        renderer.clear();
        renderer.setRenderTarget(null);
        mirrors = false;
    };
    const pace = createPace(() => {
        if (mirrors) stopMirroring();
        else quality = Math.max(MIN_QUALITY, quality * 0.75);
    });

    const fit = ({ clientWidth: width, clientHeight: height }) => {
        const ratio = Math.min(devicePixelRatio, MAX_PIXEL_RATIO) * quality;
        renderer.getSize(size);
        if (size.x === width && size.y === height && renderer.getPixelRatio() === ratio) return;
        renderer.setPixelRatio(ratio);
        renderer.setSize(width, height, false);
        if (mirrors) asphalt.getRenderTarget().setSize(Math.ceil((width * ratio) / 2), Math.ceil((height * ratio) / 2));
    };

    /** Has the driver build the shaders beside the page: the first time it takes it seconds. */
    const warmUp = async () => {
        const onScreen = renderer.compileAsync(scene, camera);
        // What is mirrored is developed otherwise, so its shaders are others.
        renderer.setRenderTarget(asphalt.getRenderTarget());
        const mirrored = renderer.compileAsync(scene, camera);
        renderer.setRenderTarget(null);
        await Promise.all([onScreen, mirrored]);
    };

    return {
        async setYear({ weeks, texels, today }) {
            const days = new THREE.DataTexture(texels, weeks, FLOORS);
            days.needsUpdate = true;
            uniforms.uDays.value = days;
            uniforms.uWeeks.value = weeks;
            uniforms.uToday.value.set(today.week, today.floor);
            ({ glow, asphalt } = buildBlock(scene, uniforms, weeks, today));
            light.fallOn(today.week);
            renderer.shadowMap.needsUpdate = true;
            await warmUp();
        },
        setCover(image) {
            const cover = new THREE.Texture(image);
            cover.flipY = false;
            cover.needsUpdate = true;
            uniforms.uCover.value.dispose();
            uniforms.uCover.value = cover;
        },
        draw(view, copy) {
            pace(performance.now());
            const shown = copy ?? canvas;
            fit(shown);
            const { dawn = 0, cover = 0, hover, lit } = view;
            uniforms.uLit.value = lit;
            uniforms.uDawn.value = dawn;
            uniforms.uCoverOn.value = cover;
            if (hover) uniforms.uHover.value.set(hover.week, hover.floor, 1);
            else uniforms.uHover.value.setZ(0);
            light.setDawn(dawn);
            glow.opacity = 1 - dawn;
            // From inside the room there is no street to be seen.
            asphalt.visible = view.z > 1.5;
            aimCamera(camera, view, shown.clientWidth / shown.clientHeight);
            renderer.render(scene, camera);
            if (!copy) return;
            if (copy.width !== canvas.width) copy.width = canvas.width;
            if (copy.height !== canvas.height) copy.height = canvas.height;
            const pen = copy.getContext('2d');
            pen.clearRect(0, 0, copy.width, copy.height);
            pen.drawImage(canvas, 0, 0);
        },
    };
}
